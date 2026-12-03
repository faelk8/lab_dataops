"""Local configuration adapters used by Spark Declarative Pipelines."""

from __future__ import annotations

import os


def input_fixture_path(default: str) -> str:
    """Return the configured synthetic input path or its repository default.

    Args:
        default: Fixture path relative to the repository root.

    Returns:
        Configured local path to the input JSONL file.
    """
    return os.environ.get("DATAOPS_AI_INPUT_PATH", default)


def maximum_ingestion_lag_seconds() -> int | None:
    """Return the optional, explicitly configured ingestion-lag threshold.

    The pipeline has no universal operational default. A value is supplied by
    the caller for a dataset/run, which keeps policy decisions outside code.
    """
    raw_value = os.environ.get("DATAOPS_AI_MAX_INGESTION_LAG_SECONDS")
    if raw_value is None:
        return None
    try:
        value = int(raw_value)
    except ValueError as error:
        raise ValueError("DATAOPS_AI_MAX_INGESTION_LAG_SECONDS deve ser inteiro") from error
    if value <= 0:
        raise ValueError("DATAOPS_AI_MAX_INGESTION_LAG_SECONDS deve ser positivo")
    return value
