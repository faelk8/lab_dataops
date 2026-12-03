"""SQLAlchemy repository with bounded queries and append-only annotations."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from dataops_ai.domain.incidents.models import (
    Incident,
    IncidentAction,
    IncidentAnnotation,
    IncidentStatus,
    QualityRun,
    QualityState,
)
from dataops_ai.infrastructure.incidents.database import IncidentDatabase
from dataops_ai.infrastructure.incidents.models import (
    IncidentAnnotationRecord,
    IncidentRecord,
    QualityRunRecord,
)

_MAX_LIMIT = 5000
_SECRET_PATTERN = re.compile(
    r"(?i)(api[_-]?key|password|passwd|token|secret|authorization)\s*[:=]\s*[^\s,;]+"
)
_BEARER_PATTERN = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]+=*")
_EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")


class SqlAlchemyIncidentRepository:
    """Adapter implementing run, incident and audit persistence."""

    def __init__(self, database: IncidentDatabase) -> None:
        """Keep the process-wide database/session factory, not a session."""
        self._database = database

    def record_evaluation(self, run: QualityRun, incidents: Sequence[Incident]) -> None:
        """Upsert the run snapshot and add only new deterministic incidents.

        The original observed/expected/evidence fields are written once. Replay
        only advances `last_seen` so a human annotation never rewrites evidence.
        """
        with self._database.session() as session:
            run_record = session.scalar(
                select(QualityRunRecord).where(
                    QualityRunRecord.run_id == run.run_id,
                    QualityRunRecord.dataset_id == run.dataset_id,
                )
            )
            if run_record is None:
                run_record = QualityRunRecord(
                    run_id=run.run_id,
                    dataset_id=run.dataset_id,
                    state=run.state.value,
                    evaluated_at=_naive_utc(run.evaluated_at),
                    input_records=run.input_records,
                    valid_records=run.valid_records,
                    invalid_records=run.invalid_records,
                    duplicate_event_ids=run.duplicate_event_ids,
                    unknown_reasons_json=json.dumps(
                        [_safe(reason) for reason in run.unknown_reasons], ensure_ascii=False
                    ),
                    gold_metrics_json=json.dumps(dict(run.gold_metrics), ensure_ascii=False),
                )
                session.add(run_record)
            else:
                run_record.state = run.state.value
                run_record.evaluated_at = _naive_utc(run.evaluated_at)
                run_record.input_records = run.input_records
                run_record.valid_records = run.valid_records
                run_record.invalid_records = run.invalid_records
                run_record.duplicate_event_ids = run.duplicate_event_ids
                run_record.unknown_reasons_json = json.dumps(
                    [_safe(reason) for reason in run.unknown_reasons], ensure_ascii=False
                )
                run_record.gold_metrics_json = json.dumps(
                    dict(run.gold_metrics), ensure_ascii=False
                )
            session.flush()

            for incident in incidents:
                existing = session.get(IncidentRecord, incident.incident_id)
                if existing is None:
                    session.add(
                        IncidentRecord(
                            incident_id=incident.incident_id,
                            run_id=incident.run_id,
                            dataset_id=incident.dataset_id,
                            rule=incident.rule,
                            severity=incident.severity,
                            recommended_action=_safe(incident.action),
                            owner=_safe(incident.owner),
                            observed=_safe(incident.observed),
                            expected=_safe(incident.expected),
                            evidence_json=json.dumps(
                                [_safe(value) for value in incident.evidence], ensure_ascii=False
                            ),
                            status=incident.status.value,
                            false_positive=incident.false_positive,
                            first_seen=_naive_utc(incident.first_seen),
                            last_seen=_naive_utc(incident.last_seen),
                            resolved_at=(
                                _naive_utc(incident.resolved_at)
                                if incident.resolved_at is not None
                                else None
                            ),
                        )
                    )
                else:
                    existing.last_seen = _naive_utc(incident.last_seen)

    def annotate(
        self,
        incident_id: str,
        action: IncidentAction,
        actor: str,
        note: str | None,
        created_at: datetime,
    ) -> IncidentAnnotation:
        """Append an audit annotation and update operational state only."""
        with self._database.session() as session:
            incident = session.get(IncidentRecord, incident_id)
            if incident is None:
                raise ValueError(f"incidente inexistente: {incident_id}")
            if action is IncidentAction.ACKNOWLEDGE:
                incident.status = IncidentStatus.ACKNOWLEDGED.value
            elif action is IncidentAction.RESOLVE:
                incident.status = IncidentStatus.RESOLVED.value
                incident.resolved_at = _naive_utc(created_at)
            elif action is IncidentAction.FALSE_POSITIVE:
                incident.false_positive = True
            else:  # pragma: no cover - Enum and static type make this defensive.
                raise ValueError(f"ação não suportada: {action}")
            entry = IncidentAnnotationRecord(
                incident_id=incident_id,
                action=action.value,
                actor=_safe(actor),
                note=_safe(note) if note is not None else None,
                created_at=_naive_utc(created_at),
            )
            session.add(entry)
            session.flush()
            return IncidentAnnotation(
                annotation_id=entry.id,
                incident_id=incident_id,
                action=action,
                actor=entry.actor,
                note=entry.note,
                created_at=_aware_utc(entry.created_at),
            )

    def list_runs(
        self,
        *,
        dataset_id: str | None = None,
        state: str | None = None,
        limit: int = 500,
    ) -> list[QualityRun]:
        """Return newest run snapshots with filters and bounded row count."""
        _validate_limit(limit)
        statement = select(QualityRunRecord).order_by(QualityRunRecord.evaluated_at.desc())
        if dataset_id:
            statement = statement.where(QualityRunRecord.dataset_id == dataset_id)
        if state:
            statement = statement.where(QualityRunRecord.state == state)
        with self._database.session() as session:
            records = session.scalars(statement.limit(limit)).all()
            return [_run_from_record(record) for record in records]

    def list_incidents(
        self,
        *,
        run_id: str | None = None,
        dataset_id: str | None = None,
        status: str | None = None,
        severity: str | None = None,
        limit: int = 500,
    ) -> list[Incident]:
        """Return newest incidents with finite pagination and direct filters."""
        _validate_limit(limit)
        statement = select(IncidentRecord).order_by(IncidentRecord.last_seen.desc())
        if run_id:
            statement = statement.where(IncidentRecord.run_id == run_id)
        if dataset_id:
            statement = statement.where(IncidentRecord.dataset_id == dataset_id)
        if status:
            statement = statement.where(IncidentRecord.status == status)
        if severity:
            statement = statement.where(IncidentRecord.severity == severity)
        with self._database.session() as session:
            records = session.scalars(statement.limit(limit)).all()
            return [_incident_from_record(record) for record in records]

    def get_incident(self, incident_id: str) -> Incident | None:
        """Fetch one incident without loading its annotation collection."""
        with self._database.session() as session:
            record = session.get(IncidentRecord, incident_id)
            return None if record is None else _incident_from_record(record)

    def list_annotations(self, incident_id: str) -> list[IncidentAnnotation]:
        """Return the append-only human audit log for a single incident."""
        with self._database.session() as session:
            statement = (
                select(IncidentAnnotationRecord)
                .where(IncidentAnnotationRecord.incident_id == incident_id)
                .order_by(IncidentAnnotationRecord.id)
            )
            return [
                IncidentAnnotation(
                    annotation_id=record.id,
                    incident_id=record.incident_id,
                    action=IncidentAction(record.action),
                    actor=record.actor,
                    note=record.note,
                    created_at=_aware_utc(record.created_at),
                )
                for record in session.scalars(statement).all()
            ]


def _validate_limit(limit: int) -> None:
    """Reject unbounded or nonsensical result requests."""
    if not 1 <= limit <= _MAX_LIMIT:
        raise ValueError(f"limit precisa ficar entre 1 e {_MAX_LIMIT}")


def _safe(value: str | None) -> str:
    """Redact common secrets and contact details and cap persisted text."""
    if value is None:
        return ""
    sanitized = _SECRET_PATTERN.sub(r"\1=[REDACTED]", value)
    sanitized = _BEARER_PATTERN.sub("Bearer [REDACTED]", sanitized)
    sanitized = _EMAIL_PATTERN.sub("[REDACTED_EMAIL]", sanitized)
    return sanitized[:500]


def _naive_utc(value: datetime) -> datetime:
    """Convert aware input to SQLite-compatible naive UTC storage."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps precisam informar timezone")
    return value.astimezone(UTC).replace(tzinfo=None)


def _aware_utc(value: datetime) -> datetime:
    """Restore timezone information SQLite omits on read."""
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _run_from_record(record: QualityRunRecord) -> QualityRun:
    """Convert SQL row to immutable domain snapshot."""
    reasons: list[str] = json.loads(record.unknown_reasons_json)
    metrics: dict[str, Any] = json.loads(record.gold_metrics_json)
    return QualityRun(
        run_id=record.run_id,
        dataset_id=record.dataset_id,
        state=QualityState(record.state),
        evaluated_at=_aware_utc(record.evaluated_at),
        input_records=record.input_records,
        valid_records=record.valid_records,
        invalid_records=record.invalid_records,
        duplicate_event_ids=record.duplicate_event_ids,
        unknown_reasons=tuple(reasons),
        gold_metrics=tuple(sorted((key, str(value)) for key, value in metrics.items())),
    )


def _incident_from_record(record: IncidentRecord) -> Incident:
    """Convert SQL row to immutable domain incident."""
    evidence: list[str] = json.loads(record.evidence_json)
    return Incident(
        incident_id=record.incident_id,
        run_id=record.run_id,
        dataset_id=record.dataset_id,
        rule=record.rule,
        severity=record.severity,
        action=record.recommended_action,
        owner=record.owner,
        observed=record.observed,
        expected=record.expected,
        evidence=tuple(evidence),
        status=IncidentStatus(record.status),
        false_positive=record.false_positive,
        first_seen=_aware_utc(record.first_seen),
        last_seen=_aware_utc(record.last_seen),
        resolved_at=_aware_utc(record.resolved_at) if record.resolved_at else None,
    )
