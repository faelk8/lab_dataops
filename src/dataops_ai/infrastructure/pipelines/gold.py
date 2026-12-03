"""Leitura limitada de métricas Gold Parquet produzidas pelo SDP."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pyarrow.parquet as pq  # type: ignore[import-untyped]


def read_gold(warehouse: Path, *, run_id: str, dataset_id: str) -> dict[str, Any]:
    """Seleciona exatamente uma linha Gold sem carregar datasets de eventos."""
    files = sorted((warehouse / "gold_quality_metrics").glob("part-*.parquet"))
    if not files:
        raise ValueError("Gold Parquet ausente")
    if sum(pq.ParquetFile(path).metadata.num_rows for path in files) > 5000:
        raise ValueError("Gold excede limite local de 5000 grupos")
    rows = [
        row
        for path in files
        for row in pq.read_table(path).to_pylist()
        if row["run_id"] == run_id and row["dataset_id"] == dataset_id
    ]
    if len(rows) != 1:
        raise ValueError("Gold deve conter exatamente um grupo por execução/dataset")
    return {
        key: value
        for key, value in rows[0].items()
        if key not in {"run_id", "dataset_id", "quality_state"} and value is not None
    }
