"""Políticas tipadas e resultados sanitizados de qualidade."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from enum import StrEnum

from dataops_ai.domain.contracts import CONTRACTS, DatasetName


class RuleSeverity(StrEnum):
    """Severidade associada a uma regra e usada no estado consolidado."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass(frozen=True, slots=True)
class VolumeBounds:
    """Limites inclusivos de quantidade de registros."""

    minimum: int
    maximum: int | None = None

    def __post_init__(self) -> None:
        """Rejeita limites impossíveis antes da avaliação."""
        if self.minimum < 0:
            raise ValueError("o volume mínimo não pode ser negativo")
        if self.maximum is not None and self.maximum < self.minimum:
            raise ValueError("o volume máximo precisa ser maior ou igual ao mínimo")


@dataclass(frozen=True, slots=True)
class NumericRange:
    """Faixa numérica inclusiva de um campo contratado."""

    minimum: Decimal
    maximum: Decimal

    def __post_init__(self) -> None:
        """Confirma limites finitos e ordenados."""
        if not self.minimum.is_finite() or not self.maximum.is_finite():
            raise ValueError("limites da faixa precisam ser finitos")
        if self.maximum < self.minimum:
            raise ValueError("o limite máximo precisa ser maior ou igual ao mínimo")


Threshold = VolumeBounds | NumericRange | Decimal | float | timedelta | None


@dataclass(frozen=True, slots=True)
class RuleSpec:
    """Define limite, responsabilidade e ação de uma regra ativa."""

    name: str
    threshold: Threshold
    severity: RuleSeverity
    action: str
    owner: str


@dataclass(frozen=True, slots=True)
class QualityPolicy:
    """Agrupa verificações explícitas para um dataset e seu contrato."""

    dataset_id: DatasetName
    rules: tuple[RuleSpec, ...]

    def __post_init__(self) -> None:
        """Valida nomes e tipos das regras antes de processar eventos."""
        contract = CONTRACTS[self.dataset_id]
        names = [rule.name for rule in self.rules]
        if len(names) != len(set(names)):
            raise ValueError("a política não pode repetir nomes de regra")
        if "schema" not in names:
            raise ValueError("a política precisa declarar a regra schema")

        for rule in self.rules:
            if not rule.owner.strip() or not rule.action.strip():
                raise ValueError(f"a regra {rule.name} precisa declarar owner e action")
            if rule.name == "schema":
                if rule.threshold is not None:
                    raise ValueError("a regra schema não recebe limiar")
                continue
            if rule.name == "volume":
                if not isinstance(rule.threshold, VolumeBounds):
                    raise ValueError("volume exige um limiar VolumeBounds")
                continue
            if rule.name in {"freshness", "ingestion_lag"}:
                if not isinstance(rule.threshold, timedelta) or rule.threshold <= timedelta(0):
                    raise ValueError(f"{rule.name} exige timedelta positivo")
                continue

            prefix, separator, field = rule.name.partition(":")
            if not separator or field not in contract.fields:
                raise ValueError(f"regra desconhecida ou campo fora do contrato: {rule.name}")
            if prefix in {"null_rate", "uniqueness"}:
                if isinstance(rule.threshold, bool) or not isinstance(
                    rule.threshold, (float, Decimal)
                ):
                    raise ValueError(f"{prefix} exige um limiar numérico entre 0 e 1")
                limit = Decimal(str(rule.threshold))
                if not limit.is_finite() or not Decimal(0) <= limit <= Decimal(1):
                    raise ValueError(f"{prefix} precisa estar entre 0 e 1")
                continue
            if prefix == "range" and isinstance(rule.threshold, NumericRange):
                if contract.fields[field] not in {"integer", "decimal_string"}:
                    raise ValueError(f"range exige campo numérico no contrato: {field}")
                continue
            if prefix == "consistency" and rule.threshold is None and field == "run_id":
                continue
            raise ValueError(f"tipo de limiar incompatível com a regra {rule.name}")


@dataclass(frozen=True, slots=True)
class QualityViolation:
    """Regra violada com severidade, ação e evidência sanitizada."""

    rule: str
    severity: RuleSeverity
    action: str
    owner: str
    observed: str
    expected: str
    evidence: tuple[str, ...]
