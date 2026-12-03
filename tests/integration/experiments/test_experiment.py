"""Experimento real offline, replay e recuperação após efeito interrompido."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from dataops_ai.application.experiments.runner import run_experiment
from dataops_ai.infrastructure.incidents import SqlAlchemyIncidentRepository, get_database
from dataops_ai.infrastructure.incidents.migrations import upgrade_database
from dataops_ai.infrastructure.ingestion.batch import BatchLedger


def test_experiment_matrix_and_replay(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Mede 33 decisões sem duplicar destino nem recibos na segunda execução."""
    get_database.cache_clear()
    monkeypatch.setenv("DATAOPS_AI_DB_PATH", str(tmp_path / "incidents.sqlite3"))
    database = get_database()
    upgrade_database(database)
    repository = SqlAlchemyIncidentRepository(database)
    try:
        first = run_experiment(
            tmp_path / "experiment", repository, destination_id=str(database.url)
        )
        counts = (len(repository.list_runs()), len(repository.list_incidents()))
        replay = run_experiment(
            tmp_path / "experiment", repository, destination_id=str(database.url)
        )
        assert first["processed_batches"] == replay["skipped_batches"] == 33
        assert first["skipped_batches"] == replay["processed_batches"] == 0
        assert first["matrix"] == replay["matrix"]
        assert sum(first["matrix"].values()) == 33
        assert counts == (len(repository.list_runs()), len(repository.list_incidents()))
        units = first["units"]
        assert all(unit["detected"] for unit in units if unit["scenario"] == "source_outage")
        assert all(
            "freshness" in unit["rules"] for unit in units if unit["scenario"] == "source_outage"
        )
        assert all(unit["cell"] == "TN" for unit in units if unit["scenario"] == "normal")
        database.engine.dispose()
        get_database.cache_clear()
        monkeypatch.setenv("DATAOPS_AI_DB_PATH", str(tmp_path / "another.sqlite3"))
        other_database = get_database()
        upgrade_database(other_database)
        try:
            other_repository = SqlAlchemyIncidentRepository(other_database)
            new_destination = run_experiment(
                tmp_path / "experiment", other_repository, destination_id=str(other_database.url)
            )
            assert new_destination["processed_batches"] == 33
            assert len(other_repository.list_runs()) == 33
        finally:
            other_database.engine.dispose()

    finally:
        database.engine.dispose()
        get_database.cache_clear()


def test_receipt_rolls_back_after_interruption(tmp_path: Path) -> None:
    """Uma falha antes do recibo deixa o lote elegível para retomada."""
    source = tmp_path / "events.jsonl"
    source.write_text("{}\n")
    ledger = BatchLedger(tmp_path / "ledger.sqlite3")
    effects: list[str] = []

    def interrupted() -> None:
        effects.append("upsert")
        raise RuntimeError("interrupção simulada após destino")

    try:
        with pytest.raises(RuntimeError):
            ledger.process(source, "run-1", datetime.now(UTC), interrupted)
        assert ledger.process(source, "run-1", datetime.now(UTC), lambda: effects.append("retry"))
        assert not ledger.process(source, "run-1", datetime.now(UTC), lambda: effects.append("bad"))
        assert effects == ["upsert", "retry"]
        source.write_text('{"changed": true}\n')
        assert ledger.process(source, "run-1", datetime.now(UTC), lambda: None)
    finally:
        ledger.close()


def test_upsert_survives_crash_before_receipt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Destino já confirmado pode ser repetido após rollback do recibo do lote."""
    from dataops_ai.application.experiments.runner import CLOCK, evaluate_batch
    from dataops_ai.domain.contracts import DatasetName
    from dataops_ai.infrastructure.generation import Scenario, generate_dataset, write_generation

    get_database.cache_clear()
    monkeypatch.setenv("DATAOPS_AI_DB_PATH", str(tmp_path / "incidents.sqlite3"))
    database = get_database()
    upgrade_database(database)
    repository = SqlAlchemyIncidentRepository(database)
    ledger = BatchLedger(tmp_path / "ledger.sqlite3")
    generated = generate_dataset(42, Scenario.SOURCE_OUTAGE, 4, (DatasetName.ORDERS,))
    path, _ = write_generation(generated, tmp_path / "source")

    def effect() -> None:
        evaluate_batch(
            path,
            generated.run_id,
            DatasetName.ORDERS,
            repository,
            evaluated_at=CLOCK,
            expected_records=4,
        )

    def interrupted() -> None:
        effect()
        raise RuntimeError("queda após commit no destino")

    try:
        with pytest.raises(RuntimeError):
            ledger.process(path, "policy-v1:clock-1", CLOCK, interrupted)
        original = repository.list_incidents()
        assert original
        assert ledger.process(path, "policy-v1:clock-1", CLOCK, effect)
        assert len(repository.list_runs()) == 1
        assert len(repository.list_incidents()) == len(original)
        assert not ledger.process(path, "policy-v1:clock-1", CLOCK, effect)
        # Novo relógio/política exige nova avaliação mesmo com conteúdo vazio igual.
        assert ledger.process(path, "policy-v1:clock-2", CLOCK, effect)
    finally:
        ledger.close()
        database.engine.dispose()
        get_database.cache_clear()
