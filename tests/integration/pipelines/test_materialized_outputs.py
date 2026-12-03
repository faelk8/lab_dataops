"""Checks persisted pipeline outputs produced by a preceding Spark run."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pyarrow.parquet as pq
import pytest


@pytest.fixture(scope="module")
def warehouse_path() -> Path:
    """Resolve the local Spark warehouse selected by the integration run."""
    configured = os.environ.get("DATAOPS_AI_PIPELINE_OUTPUT")
    if configured is None:
        pytest.skip("run spark-pipelines and set DATAOPS_AI_PIPELINE_OUTPUT to its warehouse")
    return Path(configured)


def _table(warehouse: Path, name: str) -> pq.ParquetFile:
    """Open the single-file synthetic output for a materialized table."""
    files = sorted((warehouse / name).glob("part-*.parquet"))
    assert files, f"missing Parquet output for {name}"
    return pq.ParquetFile(files[0])


def test_materialized_tables_have_parquet_schemas_and_rows(warehouse_path: Path) -> None:
    """Verify the persisted local run produced the expected dataset directories."""
    bronze = _table(warehouse_path, "bronze_events")
    silver = _table(warehouse_path, "silver_events")
    quarantine = _table(warehouse_path, "quarantine_events")
    gold = _table(warehouse_path, "gold_quality_metrics")

    assert {"raw_json", "source_path"}.issubset(bronze.schema.names)
    assert silver.metadata.num_rows == 6
    assert quarantine.metadata.num_rows == 0
    assert gold.metadata.num_rows == 3


def test_full_refresh_outputs_are_deterministic_across_clean_warehouses(
    warehouse_path: Path,
) -> None:
    """Compare canonical row hashes from two isolated full-refresh runs."""
    replay = os.environ.get("DATAOPS_AI_REPLAY_OUTPUT")
    if replay is None:
        pytest.skip("set DATAOPS_AI_REPLAY_OUTPUT to the second isolated full-refresh warehouse")
    replay_path = Path(replay)
    for name in ("bronze_events", "silver_events", "quarantine_events", "gold_quality_metrics"):
        left = pq.read_table(next((warehouse_path / name).glob("part-*.parquet")))
        right = pq.read_table(next((replay_path / name).glob("part-*.parquet")))
        left_rows = sorted(json.dumps(row, sort_keys=True, default=str) for row in left.to_pylist())
        right_rows = sorted(
            json.dumps(row, sort_keys=True, default=str) for row in right.to_pylist()
        )
        assert left.schema == right.schema
        assert (
            hashlib.sha256("\n".join(left_rows).encode()).digest()
            == hashlib.sha256("\n".join(right_rows).encode()).digest()
        )


def test_corrupt_fixture_is_quarantined_with_run_id_and_rule() -> None:
    """Check the persisted result from the CLI-generated corrupted-file scenario."""
    configured = os.environ.get("DATAOPS_AI_CORRUPT_OUTPUT")
    if configured is None:
        pytest.skip("set DATAOPS_AI_CORRUPT_OUTPUT to the corrupted-file run warehouse")
    rows = pq.read_table(
        next((Path(configured) / "quarantine_events").glob("part-*.parquet"))
    ).to_pylist()
    assert len(rows) == 1
    assert rows[0]["run_id"] == "run-67fbbc08b4f4eb3e"
    assert rows[0]["quality_rule"] == "corrupt_json"
    metrics = pq.read_table(
        next((Path(configured) / "gold_quality_metrics").glob("part-*.parquet"))
    ).to_pylist()
    assert metrics[0]["accepted_records"] == 0
    assert metrics[0]["quality_state"] == "failed"


def test_required_null_fields_are_quarantined() -> None:
    """Check the persisted CLI nulls_out_of_contract scenario."""
    configured = os.environ.get("DATAOPS_AI_NULLS_OUTPUT")
    if configured is None:
        pytest.skip("set DATAOPS_AI_NULLS_OUTPUT to the nulls scenario warehouse")
    rows = pq.read_table(
        next((Path(configured) / "quarantine_events").glob("part-*.parquet"))
    ).to_pylist()
    assert len(rows) == 2
    assert {row["quality_rule"] for row in rows} == {"required"}


def test_incompatible_schema_drift_is_quarantined() -> None:
    """Check CLI-generated type drift is labeled as schema, not malformed JSON."""
    configured = os.environ.get("DATAOPS_AI_DRIFT_OUTPUT")
    if configured is None:
        pytest.skip("set DATAOPS_AI_DRIFT_OUTPUT to the schema drift warehouse")
    rows = pq.read_table(
        next((Path(configured) / "quarantine_events").glob("part-*.parquet"))
    ).to_pylist()
    assert len(rows) == 2
    assert {row["quality_rule"] for row in rows} == {"schema"}


def test_late_arrival_is_quarantined_when_threshold_is_configured() -> None:
    """Check the pipeline applies an explicit per-run ingestion-lag threshold."""
    configured = os.environ.get("DATAOPS_AI_LATE_OUTPUT")
    if configured is None:
        pytest.skip("set DATAOPS_AI_LATE_OUTPUT to the late-arrival run warehouse")
    rows = pq.read_table(
        next((Path(configured) / "quarantine_events").glob("part-*.parquet"))
    ).to_pylist()
    assert rows
    assert {row["quality_rule"] for row in rows} == {"ingestion_lag"}
