"""Load explicit, dataset-scoped quality policies from local JSON."""

from __future__ import annotations

import json
import math
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from dataops_ai.domain.contracts import DatasetName
from dataops_ai.domain.quality import (
    NumericRange,
    QualityPolicy,
    RuleSeverity,
    RuleSpec,
    Threshold,
    VolumeBounds,
)


def load_policy(path: Path) -> QualityPolicy:
    """Read and validate a local JSON policy without loading experiment labels.

    Args:
        path: JSON file containing a dataset id and an explicit rule list.

    Returns:
        Validated domain quality policy.
    """
    try:
        payload: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"não foi possível ler a política local: {path}") from error
    if not isinstance(payload, dict) or set(payload) != {"dataset_id", "rules"}:
        raise ValueError("política deve conter somente dataset_id e rules")
    if not isinstance(payload["rules"], list):
        raise ValueError("rules precisa ser uma lista")
    try:
        dataset = DatasetName(payload["dataset_id"])
    except (ValueError, TypeError) as error:
        raise ValueError("dataset_id não existe nos contratos") from error
    rules = tuple(_rule_from_json(item) for item in payload["rules"])
    return QualityPolicy(dataset, rules)


def _rule_from_json(payload: object) -> RuleSpec:
    """Convert one strict JSON object to a typed rule spec."""
    if not isinstance(payload, dict):
        raise ValueError("cada regra precisa ser um objeto")
    allowed = {"name", "threshold", "threshold_seconds", "severity", "action", "owner"}
    if set(payload) - allowed or not {"name", "severity", "action", "owner"} <= set(payload):
        raise ValueError("regra contém campos inválidos ou campos obrigatórios ausentes")
    name = payload["name"]
    if not isinstance(name, str):
        raise ValueError("name de regra precisa ser texto")
    severity = RuleSeverity(payload["severity"])
    if name in {"freshness", "ingestion_lag"}:
        if "threshold_seconds" not in payload or "threshold" in payload:
            raise ValueError(f"{name} precisa declarar somente threshold_seconds")
        threshold: Threshold = timedelta(seconds=_positive_number(payload["threshold_seconds"]))
    else:
        if "threshold" not in payload or "threshold_seconds" in payload:
            raise ValueError(f"{name} precisa declarar threshold")
        threshold = _parse_threshold(name, payload["threshold"])
    action, owner = payload["action"], payload["owner"]
    if not isinstance(action, str) or not isinstance(owner, str):
        raise ValueError("action e owner precisam ser texto")
    return RuleSpec(name, threshold, severity, action, owner)


def _parse_threshold(name: str, value: object) -> Threshold:
    """Parse rule-specific threshold shapes with decimal-safe values."""
    if name == "schema" or name.startswith("consistency:"):
        if value is not None:
            raise ValueError(f"{name} usa threshold null")
        return None
    if name == "volume":
        if not isinstance(value, dict) or set(value) - {"minimum", "maximum"}:
            raise ValueError("volume usa objeto com minimum e maximum opcional")
        if "minimum" not in value:
            raise ValueError("volume.minimum é obrigatório")
        minimum, maximum = value["minimum"], value.get("maximum")
        if isinstance(minimum, bool) or not isinstance(minimum, int):
            raise ValueError("volume.minimum precisa ser inteiro")
        if maximum is not None and (isinstance(maximum, bool) or not isinstance(maximum, int)):
            raise ValueError("volume.maximum precisa ser inteiro")
        return VolumeBounds(minimum, maximum)
    if name.startswith("range:"):
        if not isinstance(value, dict) or set(value) != {"minimum", "maximum"}:
            raise ValueError("range usa objeto com minimum e maximum")
        try:
            return NumericRange(Decimal(str(value["minimum"])), Decimal(str(value["maximum"])))
        except InvalidOperation as error:
            raise ValueError("range exige limites numéricos válidos") from error
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} precisa ter threshold numérico")
    return Decimal(str(value))


def _positive_number(value: object) -> float:
    """Require a finite, strictly positive number for time thresholds."""
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError("threshold_seconds precisa ser número positivo")
    return float(value)
