"""Modelos SQLAlchemy para snapshots, incidentes e auditoria humana."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base declarativa das tabelas controladas por Alembic."""


class QualityRunRecord(Base):
    """Snapshot de métricas de um dataset por execução."""

    __tablename__ = "quality_runs"
    __table_args__ = (UniqueConstraint("run_id", "dataset_id", name="uq_quality_run_dataset"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    dataset_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    input_records: Mapped[int] = mapped_column(Integer, nullable=False)
    valid_records: Mapped[int] = mapped_column(Integer, nullable=False)
    invalid_records: Mapped[int] = mapped_column(Integer, nullable=False)
    duplicate_event_ids: Mapped[int] = mapped_column(Integer, nullable=False)
    unknown_reasons_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    gold_metrics_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    incidents: Mapped[list[IncidentRecord]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class IncidentRecord(Base):
    """Violação de qualidade com evidência original preservada."""

    __tablename__ = "incidents"
    __table_args__ = (
        UniqueConstraint("run_id", "dataset_id", "rule", name="uq_incident_run_dataset_rule"),
        ForeignKeyConstraint(
            ["run_id", "dataset_id"],
            ["quality_runs.run_id", "quality_runs.dataset_id"],
            ondelete="CASCADE",
        ),
        Index("ix_incidents_status_severity", "status", "severity"),
    )

    incident_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    dataset_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    rule: Mapped[str] = mapped_column(String(160), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    recommended_action: Mapped[str] = mapped_column(String(500), nullable=False)
    owner: Mapped[str] = mapped_column(String(120), nullable=False)
    observed: Mapped[str] = mapped_column(String(500), nullable=False)
    expected: Mapped[str] = mapped_column(String(500), nullable=False)
    evidence_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open", index=True)
    false_positive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    run: Mapped[QualityRunRecord] = relationship(back_populates="incidents")
    annotations: Mapped[list[IncidentAnnotationRecord]] = relationship(
        back_populates="incident",
        cascade="all, delete-orphan",
        order_by="IncidentAnnotationRecord.id",
    )


class IncidentAnnotationRecord(Base):
    """Registro append-only de interações humanas."""

    __tablename__ = "incident_annotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[str] = mapped_column(
        ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False, index=True
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    actor: Mapped[str] = mapped_column(String(120), nullable=False)
    note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    incident: Mapped[IncidentRecord] = relationship(back_populates="annotations")
