"""Relógio equivalente e corrupção sem leitura de rótulos."""

from datetime import datetime
from pathlib import Path

from dataops_ai.application.experiments.runner import CLOCK, experiment_policy
from dataops_ai.application.quality.evaluate import evaluate_quality
from dataops_ai.domain.contracts import DatasetName
from dataops_ai.infrastructure.ingestion.batch import read_observed


def test_empty_input_freshness_is_timezone_invariant(tmp_path: Path) -> None:
    """Arquivo vazio é avaliado pelo contexto/relógio; rótulo vizinho é ignorado."""
    path = tmp_path / "events.jsonl"
    path.write_text("")
    (tmp_path / "manifest.jsonl").write_text("NÃO É JSON E NÃO DEVE SER ABERTO")
    rows = read_observed(path, "orders", "run-empty")
    policy = experiment_policy(DatasetName.ORDERS, 4)
    result = evaluate_quality(rows, policy, evaluated_at=CLOCK, run_id="run-empty")
    other_zone = evaluate_quality(
        rows,
        policy,
        evaluated_at=datetime.fromisoformat("2024-12-31T22:00:00-03:00"),
        run_id="run-empty",
    )
    assert result == other_zone
    assert "freshness" in {v.rule for v in result.violations}
    assert result.state.value == "failed"


def test_corrupt_input_is_schema_violation_without_raw_payload(tmp_path: Path) -> None:
    """Arquivo inválido gera evento estrutural sem carregar conteúdo bruto sensível."""
    path = tmp_path / "events.jsonl"
    path.write_text('{"token": private, }\n')
    rows = read_observed(path, "orders", "run-corrupt")
    assert rows == [{"dataset_id": "orders", "run_id": "run-corrupt"}]
    result = evaluate_quality(
        rows, experiment_policy(DatasetName.ORDERS, 4), evaluated_at=CLOCK, run_id="run-corrupt"
    )
    assert "schema" in {v.rule for v in result.violations}
