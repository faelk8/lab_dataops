"""Testes de validação de limites e metadados de política."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest

from dataops_ai.domain.contracts import DatasetName
from dataops_ai.domain.quality import (
    NumericRange,
    QualityPolicy,
    RuleSeverity,
    RuleSpec,
    VolumeBounds,
)


def _rule(name: str, threshold: object) -> RuleSpec:
    """Cria regra de teste com metadados completos."""
    return RuleSpec(name, threshold, RuleSeverity.ERROR, "quarantine", "dataops")


def test_policy_requires_schema_rule_and_unique_names() -> None:
    """Uma política não pode omitir schema nem repetir uma regra."""
    with pytest.raises(ValueError, match="schema"):
        QualityPolicy(DatasetName.ORDERS, (_rule("volume", VolumeBounds(1)),))

    with pytest.raises(ValueError, match="repetir"):
        QualityPolicy(
            DatasetName.ORDERS,
            (
                _rule("schema", None),
                _rule("volume", VolumeBounds(1)),
                _rule("volume", VolumeBounds(2)),
            ),
        )


@pytest.mark.parametrize(
    "threshold",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
@pytest.mark.parametrize("prefix", ["null_rate", "uniqueness"])
def test_policy_rejects_non_finite_rate_limits(prefix: str, threshold: object) -> None:
    """Limites NaN ou infinitos são erros de política, nunca falhas de execução."""
    with pytest.raises(ValueError, match="entre 0 e 1"):
        QualityPolicy(
            DatasetName.ORDERS,
            (
                _rule("schema", None),
                _rule(f"{prefix}:order_id", threshold),
            ),
        )


def test_policy_rejects_range_on_non_numeric_contract_field() -> None:
    """Faixa numérica só se aplica a campos numéricos do contrato."""
    with pytest.raises(ValueError, match="campo numérico"):
        QualityPolicy(
            DatasetName.ORDERS,
            (
                _rule("schema", None),
                _rule("range:status", NumericRange(Decimal("0"), Decimal("1"))),
            ),
        )


def test_policy_validates_threshold_types_and_owner_action() -> None:
    """Toda regra ativa declara limite compatível, responsável e ação."""
    with pytest.raises(ValueError, match="owner e action"):
        QualityPolicy(
            DatasetName.ORDERS,
            (RuleSpec("schema", None, RuleSeverity.ERROR, "", "dataops"),),
        )
    with pytest.raises(ValueError, match="timedelta positivo"):
        QualityPolicy(
            DatasetName.ORDERS,
            (
                _rule("schema", None),
                _rule("freshness", timedelta(0)),
            ),
        )
