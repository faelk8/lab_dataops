"""Tipos independentes de persistência para execuções e incidentes."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class QualityState(StrEnum):
    """Estado consolidado calculado pelo avaliador."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"
    UNKNOWN = "unknown"


class IncidentStatus(StrEnum):
    """Estado operacional independente do resultado de qualidade."""

    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class IncidentAction(StrEnum):
    """Anotações humanas auditáveis sobre um incidente."""

    ACKNOWLEDGE = "acknowledge"
    RESOLVE = "resolve"
    FALSE_POSITIVE = "false_positive"


@dataclass(frozen=True, slots=True)
class QualityRun:
    """Snapshot de qualidade de um dataset em uma execução."""

    run_id: str
    dataset_id: str
    state: QualityState
    evaluated_at: datetime
    input_records: int
    valid_records: int
    invalid_records: int
    duplicate_event_ids: int
    unknown_reasons: tuple[str, ...] = ()
    gold_metrics: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class Incident:
    """Violação imutável com estado operacional separado."""

    incident_id: str
    run_id: str
    dataset_id: str
    rule: str
    severity: str
    action: str
    owner: str
    observed: str
    expected: str
    evidence: tuple[str, ...]
    status: IncidentStatus
    false_positive: bool
    first_seen: datetime
    last_seen: datetime
    resolved_at: datetime | None


@dataclass(frozen=True, slots=True)
class IncidentAnnotation:
    """Ação humana registrada sem editar a evidência original."""

    annotation_id: int
    incident_id: str
    action: IncidentAction
    actor: str
    note: str | None
    created_at: datetime
