"""Gold importado exige grupo único conhecido e reconcilia todos os part files."""

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from dataops_ai.infrastructure.pipelines.gold import read_gold


def test_gold_multiple_parts_and_missing_group(tmp_path: Path) -> None:
    """Lê a partição correta e rejeita ausência/duplicidade sem agregar cegamente."""
    target = tmp_path / "gold_quality_metrics"
    target.mkdir()
    for index in range(2):
        pq.write_table(
            pa.Table.from_pylist(
                [
                    {
                        "run_id": f"run-{index}",
                        "dataset_id": "orders",
                        "accepted_records": 4,
                        "average_order_quantity": None,
                        "quality_state": "healthy",
                    }
                ]
            ),
            target / f"part-{index}.parquet",
        )
    assert read_gold(tmp_path, run_id="run-1", dataset_id="orders") == {"accepted_records": 4}
    with pytest.raises(ValueError, match="exatamente um"):
        read_gold(tmp_path, run_id="unknown", dataset_id="orders")
    pq.write_table(pq.read_table(target / "part-1.parquet"), target / "part-duplicate.parquet")
    with pytest.raises(ValueError, match="exatamente um"):
        read_gold(tmp_path, run_id="run-1", dataset_id="orders")
