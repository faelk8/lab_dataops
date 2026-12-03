"""CLI integration for explicit local migration and evaluation persistence."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from dataops_ai.cli import main
from dataops_ai.domain.contracts import DatasetName
from dataops_ai.infrastructure.generation import Scenario, generate_dataset, write_generation
from dataops_ai.infrastructure.incidents import SqlAlchemyIncidentRepository, get_database


def test_cli_initializes_database_evaluates_observed_jsonl_and_stores_run(
    tmp_path: Path, monkeypatch: object, capsys: object
) -> None:
    """The operational commands need only observed inputs and an explicit policy."""
    database_path = tmp_path / "incidents.sqlite3"
    monkeypatch.setenv("DATAOPS_AI_DB_PATH", str(database_path))  # type: ignore[attr-defined]
    get_database.cache_clear()
    generated = generate_dataset(
        seed=23,
        scenario=Scenario.NORMAL,
        records_per_dataset=2,
        datasets=(DatasetName.ORDERS,),
        event_start=datetime(2025, 1, 1, tzinfo=UTC),
    )
    input_path, _manifest_path = write_generation(generated, tmp_path / "generated")
    observed_path = tmp_path / "observed.jsonl"
    observed_path.write_text(input_path.read_text(encoding="utf-8"), encoding="utf-8")
    policy_path = tmp_path / "orders-policy.json"
    policy_path.write_text(
        json.dumps(
            {
                "dataset_id": "orders",
                "rules": [
                    {
                        "name": "schema",
                        "threshold": None,
                        "severity": "error",
                        "action": "investigate contract",
                        "owner": "data-quality",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    assert main(["incidents", "init", "--database", str(database_path)]) == 0
    assert (
        main(
            [
                "evaluate",
                "--input",
                str(observed_path),
                "--policy",
                str(policy_path),
                "--evaluated-at",
                "2025-01-01T01:00:00Z",
                "--database",
                str(database_path),
            ]
        )
        == 0
    )
    output = capsys.readouterr().out  # type: ignore[attr-defined]
    assert "state=healthy" in output
    assert "incidents=0" in output

    database = get_database()
    repository = SqlAlchemyIncidentRepository(database)
    runs = repository.list_runs(dataset_id="orders")
    assert len(runs) == 1
    assert runs[0].run_id == generated.run_id
    assert runs[0].state.value == "healthy"
    database.engine.dispose()
    get_database.cache_clear()
