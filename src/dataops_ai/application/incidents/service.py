"""Casos de uso que transformam avaliações em registros operacionais."""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from numbers import Number
from typing import Protocol

from dataops_ai.application.quality.evaluate import QualityResult
from dataops_ai.domain.incidents.models import (
    Incident,
    IncidentAction,
    IncidentAnnotation,
    IncidentStatus,
    QualityRun,
    QualityState,
)

_ALLOWED_GOLD_METRICS = frozenset(
    {
        "accepted_records",
        "quarantined_records",
        "unique_event_ids",
        "duplicate_records",
        "average_order_quantity",
    }
)


class IncidentRepository(Protocol):
    """Porta de persistência para armazenamento local de qualidade."""

    def record_evaluation(self, run: QualityRun, incidents: Sequence[Incident]) -> None:
        """Persiste atomicamente o snapshot e suas violações."""

    def annotate(
        self,
        incident_id: str,
        action: IncidentAction,
        actor: str,
        note: str | None,
        created_at: datetime,
    ) -> IncidentAnnotation:
        """Registra uma anotação e atualiza somente o estado operacional."""

    def list_runs(
        self, *, dataset_id: str | None = None, state: str | None = None, limit: int = 500
    ) -> list[QualityRun]:
        """Lista snapshots com filtros opcionais e limite finito."""

    def list_incidents(
        self,
        *,
        run_id: str | None = None,
        dataset_id: str | None = None,
        status: str | None = None,
        severity: str | None = None,
        limit: int = 500,
    ) -> list[Incident]:
        """Lista incidentes operacionais com limite finito."""

    def get_incident(self, incident_id: str) -> Incident | None:
        """Retorna incidente pelo identificador determinístico."""


def persist_quality_result(
    result: QualityResult,
    repository: IncidentRepository,
    *,
    evaluated_at: datetime,
    gold_metrics: Mapping[str, object] | None = None,
) -> tuple[Incident, ...]:
    """Salva uma avaliação e suas violações, sem acessar o manifesto.

    Args:
        result: Resultado já calculado pelo avaliador puro.
        repository: Adaptador de persistência fornecido pela aplicação.
        evaluated_at: Instante UTC usado na avaliação original.
        gold_metrics: Métricas observadas pelo pipeline Spark, se disponíveis.

    Returns:
        Incidentes derivados do resultado.
    """
    if evaluated_at.tzinfo is None or evaluated_at.utcoffset() is None:
        raise ValueError("evaluated_at precisa informar timezone")
    timestamp = evaluated_at.astimezone(UTC)
    incidents = tuple(
        Incident(
            incident_id=_incident_id(result.run_id, result.dataset_id, violation.rule),
            run_id=result.run_id,
            dataset_id=result.dataset_id,
            rule=violation.rule,
            severity=violation.severity.value,
            action=violation.action,
            owner=violation.owner,
            observed=violation.observed,
            expected=violation.expected,
            evidence=violation.evidence,
            status=IncidentStatus.OPEN,
            false_positive=False,
            first_seen=timestamp,
            last_seen=timestamp,
            resolved_at=None,
        )
        for violation in result.violations
    )
    metrics = _validated_gold_metrics(gold_metrics or {})
    run = QualityRun(
        run_id=result.run_id,
        dataset_id=result.dataset_id,
        state=QualityState(result.state.value),
        evaluated_at=timestamp,
        input_records=result.metrics.input_records,
        valid_records=result.metrics.contract_valid_records,
        invalid_records=result.metrics.contract_invalid_records,
        duplicate_event_ids=result.metrics.duplicate_event_ids,
        unknown_reasons=tuple(result.unknown_reasons),
        gold_metrics=tuple(sorted(metrics.items())),
    )
    repository.record_evaluation(run, incidents)
    return incidents


def _validated_gold_metrics(metrics: Mapping[str, object]) -> dict[str, str]:
    """Allow only known numeric Gold measures and reject embedded metadata.

    Args:
        metrics: Optional observed Gold fields passed by the caller.

    Returns:
        Whitelisted finite values serialized as decimal strings.

    Raises:
        ValueError: If a key is unknown or its value is not finite numeric data.
    """
    unknown = set(metrics) - _ALLOWED_GOLD_METRICS
    if unknown:
        raise ValueError(f"métrica Gold não permitida: {', '.join(sorted(unknown))}")
    sanitized: dict[str, str] = {}
    for name, value in metrics.items():
        if isinstance(value, bool) or not isinstance(value, Number | Decimal):
            raise ValueError(f"métrica Gold {name} precisa ser numérica")
        try:
            decimal_value = Decimal(str(value))
        except (InvalidOperation, ValueError) as error:
            raise ValueError(f"métrica Gold {name} precisa ser numérica finita") from error
        if not decimal_value.is_finite():
            raise ValueError(f"métrica Gold {name} precisa ser finita")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"métrica Gold {name} precisa ser finita")
        sanitized[name] = str(decimal_value)
    return sanitized


def annotate_incident(
    repository: IncidentRepository,
    incident_id: str,
    action: IncidentAction,
    *,
    actor: str,
    note: str | None = None,
    created_at: datetime | None = None,
) -> IncidentAnnotation:
    """Registra uma ação humana usando relógio UTC controlável em testes."""
    if not actor.strip():
        raise ValueError("actor não pode ficar vazio")
    if note is not None and len(note) > 500:
        raise ValueError("note deve ter no máximo 500 caracteres")
    timestamp = created_at or datetime.now(UTC)
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("created_at precisa informar timezone")
    return repository.annotate(incident_id, action, actor.strip(), note, timestamp.astimezone(UTC))


def _incident_id(run_id: str, dataset_id: str, rule: str) -> str:
    """Cria chave estável para impedir duplicidade em replay."""
    value = "\0".join((run_id, dataset_id, rule)).encode()
    return hashlib.sha256(value).hexdigest()
