"""Initial schema for quality runs, incidents, and human annotations."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_incident_store"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create normalized local incident tables and indexes."""
    op.create_table(
        "quality_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("run_id", sa.String(160), nullable=False),
        sa.Column("dataset_id", sa.String(80), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("input_records", sa.Integer(), nullable=False),
        sa.Column("valid_records", sa.Integer(), nullable=False),
        sa.Column("invalid_records", sa.Integer(), nullable=False),
        sa.Column("duplicate_event_ids", sa.Integer(), nullable=False),
        sa.Column("unknown_reasons_json", sa.Text(), nullable=False),
        sa.Column("gold_metrics_json", sa.Text(), nullable=False),
        sa.UniqueConstraint("run_id", "dataset_id", name="uq_quality_run_dataset"),
    )
    op.create_index("ix_quality_runs_run_id", "quality_runs", ["run_id"])
    op.create_index("ix_quality_runs_dataset_id", "quality_runs", ["dataset_id"])
    op.create_index("ix_quality_runs_state", "quality_runs", ["state"])
    op.create_table(
        "incidents",
        sa.Column("incident_id", sa.String(64), primary_key=True),
        sa.Column("run_id", sa.String(160), nullable=False),
        sa.Column("dataset_id", sa.String(80), nullable=False),
        sa.Column("rule", sa.String(160), nullable=False),
        sa.Column("severity", sa.String(24), nullable=False),
        sa.Column("recommended_action", sa.String(500), nullable=False),
        sa.Column("owner", sa.String(120), nullable=False),
        sa.Column("observed", sa.String(500), nullable=False),
        sa.Column("expected", sa.String(500), nullable=False),
        sa.Column("evidence_json", sa.Text(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("false_positive", sa.Boolean(), nullable=False),
        sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["run_id", "dataset_id"],
            ["quality_runs.run_id", "quality_runs.dataset_id"],
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("run_id", "dataset_id", "rule", name="uq_incident_run_dataset_rule"),
    )
    op.create_index("ix_incidents_run_id", "incidents", ["run_id"])
    op.create_index("ix_incidents_dataset_id", "incidents", ["dataset_id"])
    op.create_index("ix_incidents_severity", "incidents", ["severity"])
    op.create_index("ix_incidents_status", "incidents", ["status"])
    op.create_index("ix_incidents_status_severity", "incidents", ["status", "severity"])
    op.create_table(
        "incident_annotations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("incident_id", sa.String(64), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("actor", sa.String(120), nullable=False),
        sa.Column("note", sa.String(500)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.incident_id"], ondelete="CASCADE"),
    )
    op.create_index("ix_incident_annotations_incident_id", "incident_annotations", ["incident_id"])


def downgrade() -> None:
    """Remove the initial local incident schema."""
    op.drop_index("ix_incident_annotations_incident_id", table_name="incident_annotations")
    op.drop_table("incident_annotations")
    op.drop_index("ix_incidents_status_severity", table_name="incidents")
    op.drop_index("ix_incidents_status", table_name="incidents")
    op.drop_index("ix_incidents_severity", table_name="incidents")
    op.drop_index("ix_incidents_dataset_id", table_name="incidents")
    op.drop_index("ix_incidents_run_id", table_name="incidents")
    op.drop_table("incidents")
    op.drop_index("ix_quality_runs_state", table_name="quality_runs")
    op.drop_index("ix_quality_runs_dataset_id", table_name="quality_runs")
    op.drop_index("ix_quality_runs_run_id", table_name="quality_runs")
    op.drop_table("quality_runs")
