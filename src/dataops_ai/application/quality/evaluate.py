"""Avaliação determinística de um lote sem acesso a manifesto ou serviços."""

from __future__ import annotations

import hashlib
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from enum import StrEnum

from dataops_ai.domain.contracts import CONTRACTS, DatasetContract, validate_event
from dataops_ai.domain.quality import (
    NumericRange,
    QualityPolicy,
    QualityViolation,
    RuleSeverity,
    RuleSpec,
    VolumeBounds,
)


class QualityState(StrEnum):
    """Estado consolidado de qualidade de uma execução."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"
    UNKNOWN = "unknown"


class QualityEvaluationError(ValueError):
    """Erro técnico de argumentos ou composição do avaliador."""


@dataclass(frozen=True, slots=True)
class QualityMetrics:
    """Contagens observadas sem acumular valores de outras execuções."""

    input_records: int
    contract_valid_records: int
    contract_invalid_records: int
    duplicate_event_ids: int
    observed_run_ids: tuple[str, ...]
    null_counts: tuple[tuple[str, int], ...]
    latest_event_time: datetime | None


@dataclass(frozen=True, slots=True)
class QualityResult:
    """Resultado imutável de um dataset e run_id."""

    run_id: str
    dataset_id: str
    state: QualityState
    metrics: QualityMetrics
    violations: tuple[QualityViolation, ...]
    unknown_reasons: tuple[str, ...]


def evaluate_quality(
    records: Iterable[Mapping[str, object]],
    policy: QualityPolicy,
    *,
    evaluated_at: datetime | None,
    run_id: str | None = None,
) -> QualityResult:
    """Avalia eventos em memória usando contrato e política do dataset.

    Args:
        records: Eventos de entrada destinados ao detector.
        policy: Regras explícitas e específicas do dataset.
        evaluated_at: Relógio controlado para freshness e atraso.
        run_id: Identificador explícito, necessário para lotes vazios auditáveis.

    Returns:
        Estado, métricas, violações sanitizadas e evidências que faltam.

    Raises:
        QualityEvaluationError: Se argumentos técnicos ou estrutura de entrada forem inválidos.
    """
    if evaluated_at is not None and (
        evaluated_at.tzinfo is None or evaluated_at.utcoffset() is None
    ):
        raise QualityEvaluationError("evaluated_at precisa conter timezone explícito")

    snapshot: list[dict[str, object]] = []
    for record in records:
        if not isinstance(record, Mapping):
            raise QualityEvaluationError("cada evento precisa ser um mapping")
        snapshot.append(dict(record))

    contract = CONTRACTS[policy.dataset_id]
    selected_run_id = _select_run_id(snapshot, run_id)
    rules = {rule.name: rule for rule in policy.rules}
    violations: list[QualityViolation] = []
    unknown: list[str] = []

    _check_schema(snapshot, contract, rules["schema"], violations, unknown)
    _check_volume(snapshot, rules.get("volume"), violations)
    _check_freshness(snapshot, rules.get("freshness"), evaluated_at, violations, unknown)
    _check_ingestion_lag(snapshot, rules.get("ingestion_lag"), violations, unknown)
    _check_field_rules(snapshot, rules, violations, unknown)
    _check_consistency(snapshot, rules, violations)

    event_id_counts = Counter(
        str(record["event_id"])
        for record in snapshot
        if isinstance(record.get("event_id"), str) and record["event_id"]
    )
    run_ids = tuple(
        sorted(
            {
                str(record["run_id"])
                for record in snapshot
                if isinstance(record.get("run_id"), str) and record["run_id"]
            }
        )
    )
    invalid_records = sum(bool(validate_event(record, contract)) for record in snapshot)
    event_times = [_parse_utc(record.get("event_time")) for record in snapshot]
    latest_event_time = max((value for value in event_times if value is not None), default=None)

    return QualityResult(
        run_id=selected_run_id,
        dataset_id=policy.dataset_id.value,
        state=_summarize_state(violations, unknown),
        metrics=QualityMetrics(
            input_records=len(snapshot),
            contract_valid_records=len(snapshot) - invalid_records,
            contract_invalid_records=invalid_records,
            duplicate_event_ids=sum(count - 1 for count in event_id_counts.values() if count > 1),
            observed_run_ids=run_ids,
            null_counts=_null_counts(snapshot, contract),
            latest_event_time=latest_event_time,
        ),
        violations=tuple(violations),
        unknown_reasons=tuple(sorted(set(unknown))),
    )


def _select_run_id(records: list[dict[str, object]], requested: str | None) -> str:
    """Escolhe o identificador sem abrir o manifesto."""
    if requested is not None:
        if not requested.strip():
            raise QualityEvaluationError("run_id explícito não pode ser vazio")
        return requested
    for record in records:
        value = record.get("run_id")
        if isinstance(value, str) and value.strip():
            return value
    return "run-unknown"


def _check_schema(
    records: list[dict[str, object]],
    contract: DatasetContract,
    rule: RuleSpec,
    violations: list[QualityViolation],
    unknown: list[str],
) -> None:
    """Agrega violações do contrato sem vazar valores do evento."""
    invalid = [(record, validate_event(record, contract)) for record in records]
    invalid = [(record, issues) for record, issues in invalid if issues]
    if not records:
        unknown.append("schema: nenhum registro disponível para validar")
    elif invalid:
        fingerprints = tuple(_fingerprint(record) for record, _ in invalid[:5])
        violations.append(
            _violation(
                rule,
                f"{len(invalid)} registro(s) inválido(s)",
                f"contrato {contract.schema_version} válido",
                fingerprints,
            )
        )


def _check_volume(
    records: list[dict[str, object]],
    rule: RuleSpec | None,
    violations: list[QualityViolation],
) -> None:
    """Aplica limites inclusivos de volume configurados na política."""
    if rule is None:
        return
    bounds = rule.threshold
    assert isinstance(bounds, VolumeBounds)
    count = len(records)
    if count < bounds.minimum or (bounds.maximum is not None and count > bounds.maximum):
        maximum = "sem limite" if bounds.maximum is None else str(bounds.maximum)
        violations.append(
            _violation(rule, f"{count} registro(s)", f"[{bounds.minimum}, {maximum}]")
        )


def _check_freshness(
    records: list[dict[str, object]],
    rule: RuleSpec | None,
    evaluated_at: datetime | None,
    violations: list[QualityViolation],
    unknown: list[str],
) -> None:
    """Compara o evento mais recente ao relógio UTC de avaliação."""
    if rule is None:
        return
    if evaluated_at is None:
        unknown.append("freshness: relógio de avaliação ausente")
        return
    if not records:
        violations.append(
            _violation(rule, "nenhum evento recebido", "evento dentro da janela configurada")
        )
        return
    timestamps = [_parse_utc(record.get("event_time")) for record in records]
    latest = max((value for value in timestamps if value is not None), default=None)
    if latest is None:
        unknown.append("freshness: nenhum event_time UTC válido disponível")
        return
    age = evaluated_at.astimezone(UTC) - latest
    threshold = rule.threshold
    assert isinstance(threshold, timedelta)
    if age > threshold:
        violations.append(_violation(rule, str(age), f"idade <= {threshold}"))


def _check_ingestion_lag(
    records: list[dict[str, object]],
    rule: RuleSpec | None,
    violations: list[QualityViolation],
    unknown: list[str],
) -> None:
    """Compara event-time e ingestão sem confundir atraso com freshness."""
    if rule is None:
        return
    lags: list[timedelta] = []
    for record in records:
        event_time = _parse_utc(record.get("event_time"))
        ingested_at = _parse_utc(record.get("ingested_at"))
        if event_time is not None and ingested_at is not None:
            lags.append(ingested_at - event_time)
    if not lags:
        unknown.append("ingestion_lag: timestamps UTC válidos não disponíveis")
        return
    threshold = rule.threshold
    assert isinstance(threshold, timedelta)
    late_count = sum(lag > threshold for lag in lags)
    if late_count:
        violations.append(
            _violation(
                rule,
                f"{late_count}/{len(lags)} evento(s) acima do limite",
                f"atraso <= {threshold}",
            )
        )


def _check_field_rules(
    records: list[dict[str, object]],
    rules: dict[str, RuleSpec],
    violations: list[QualityViolation],
    unknown: list[str],
) -> None:
    """Avalia null-rate, unicidade e faixas para cada campo configurado."""
    for name, rule in rules.items():
        prefix, separator, field = name.partition(":")
        if not separator or prefix not in {"null_rate", "uniqueness", "range"}:
            continue
        if not records:
            unknown.append(f"{name}: nenhum registro disponível para medir")
            continue
        values = [record.get(field) for record in records]
        if prefix == "null_rate":
            observed = sum(value is None for value in values) / len(records)
            limit = Decimal(str(rule.threshold))
            if Decimal(str(observed)) > limit:
                violations.append(_violation(rule, f"taxa de nulos {observed:.6f}", f"<= {limit}"))
            continue
        measured = [value for value in values if value is not None]
        if not measured:
            unknown.append(f"{name}: nenhum valor não nulo disponível")
            continue
        if prefix == "uniqueness":
            duplicate_count = len(measured) - len({str(value) for value in measured})
            rate = duplicate_count / len(measured)
            limit = Decimal(str(rule.threshold))
            if Decimal(str(rate)) > limit:
                violations.append(
                    _violation(
                        rule,
                        f"{duplicate_count} duplicata(s), taxa {rate:.6f}",
                        f"taxa <= {limit}",
                    )
                )
            continue
        bounds = rule.threshold
        assert isinstance(bounds, NumericRange)
        out_of_range = 0
        for value in measured:
            try:
                number = Decimal(str(value))
            except (InvalidOperation, ValueError):
                out_of_range += 1
                continue
            if not number.is_finite() or not bounds.minimum <= number <= bounds.maximum:
                out_of_range += 1
        if out_of_range:
            violations.append(
                _violation(
                    rule,
                    f"{out_of_range}/{len(measured)} valor(es) fora da faixa",
                    f"[{bounds.minimum}, {bounds.maximum}]",
                )
            )


def _check_consistency(
    records: list[dict[str, object]],
    rules: dict[str, RuleSpec],
    violations: list[QualityViolation],
) -> None:
    """Detecta mistura de run_id se houver regra explícita na política."""
    rule = rules.get("consistency:run_id")
    if rule is None or not records:
        return
    observed = {
        str(record.get("run_id"))
        for record in records
        if isinstance(record.get("run_id"), str) and record.get("run_id")
    }
    if len(observed) > 1:
        violations.append(_violation(rule, f"{len(observed)} run_id(s) distintos", "um run_id"))


def _null_counts(
    records: list[dict[str, object]], contract: DatasetContract
) -> tuple[tuple[str, int], ...]:
    """Conta nulos ou campos ausentes em ordem estável do contrato."""
    return tuple(
        (field, sum(record.get(field) is None for record in records))
        for field in contract.fields
        if any(record.get(field) is None for record in records)
    )


def _parse_utc(value: object) -> datetime | None:
    """Converte somente ISO-8601 com Z para datetime UTC."""
    if not isinstance(value, str) or not value.endswith("Z"):
        return None
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        return None
    if parsed.utcoffset() != timedelta(0):
        return None
    return parsed.astimezone(UTC)


def _fingerprint(record: Mapping[str, object]) -> str:
    """Cria evidência curta sem publicar identificador ou payload em claro."""
    event_id = str(record.get("event_id", "missing-event-id"))
    digest = hashlib.sha256(event_id.encode("utf-8")).hexdigest()[:12]
    return f"event:{digest}"


def _violation(
    rule: RuleSpec, observed: str, expected: str, evidence: tuple[str, ...] = ()
) -> QualityViolation:
    """Produz violação com resposta e responsabilidade declaradas na política."""
    evidence = evidence or (f"observed:{observed}", f"expected:{expected}")
    return QualityViolation(
        rule=rule.name,
        severity=rule.severity,
        action=rule.action,
        owner=rule.owner,
        observed=observed,
        expected=expected,
        evidence=evidence,
    )


def _summarize_state(violations: list[QualityViolation], unknown: list[str]) -> QualityState:
    """Prioriza erros, depois alertas, falta de evidência e por fim saúde."""
    severities = {violation.severity for violation in violations}
    if RuleSeverity.CRITICAL in severities or RuleSeverity.ERROR in severities:
        return QualityState.FAILED
    if RuleSeverity.WARNING in severities:
        return QualityState.DEGRADED
    if unknown:
        return QualityState.UNKNOWN
    return QualityState.HEALTHY
