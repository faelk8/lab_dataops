"""Regression tests for Gold metric validation and dashboard filtering."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from dataops_ai.application.incidents.dashboard import (
    count_active_incidents,
    filter_incidents_for_runs,
)
from dataops_ai.application.incidents.service import persist_quality_result
from dataops_ai.application.quality.evaluate import evaluate_quality
from dataops_ai.cli import _run_dashboard
from dataops_ai.domain.contracts import DatasetName
from dataops_ai.domain.incidents.models import (
    Incident,
    IncidentStatus,
    QualityRun,
    QualityState,
)
from dataops_ai.domain.quality import QualityPolicy, RuleSeverity, RuleSpec


@dataclass
class CapturedRepository:
    """Minimal repository spy for validating values before persistence."""

    run: QualityRun | None = None

    def record_evaluation(self, run: QualityRun, incidents: object) -> None:
        self.run = run


def _unknown_result():
    """Return an UNKNOWN result with no incident rows for focused tests."""
    policy = QualityPolicy(
        DatasetName.ORDERS,
        (RuleSpec("schema", None, RuleSeverity.ERROR, "inspect", "quality"),),
    )
    return evaluate_quality(
        [], policy, evaluated_at=datetime(2025, 1, 1, tzinfo=UTC), run_id="run-hardening"
    )


@pytest.mark.parametrize(
    "metrics",
    [
        {"expected_incident_type": "failed"},
        {"accepted_records": "token=private-value"},
        {"accepted_records": {"value": 3}},
        {"accepted_records": float("nan")},
        {"accepted_records": float("inf")},
    ],
)
def test_persist_rejects_unapproved_or_non_numeric_gold_metrics(
    metrics: dict[str, object],
) -> None:
    """Gold metadata and secret-bearing strings never reach the repository."""
    repository = CapturedRepository()

    with pytest.raises(ValueError, match="métrica Gold"):
        persist_quality_result(
            _unknown_result(),
            repository,  # type: ignore[arg-type]
            evaluated_at=datetime(2025, 1, 1, tzinfo=UTC),
            gold_metrics=metrics,
        )

    assert repository.run is None


def test_persist_accepts_only_known_finite_numeric_gold_measures() -> None:
    """Whitelisted numbers are normalized and persisted without metadata."""
    repository = CapturedRepository()
    persist_quality_result(
        _unknown_result(),
        repository,  # type: ignore[arg-type]
        evaluated_at=datetime(2025, 1, 1, tzinfo=UTC),
        gold_metrics={"accepted_records": 3, "average_order_quantity": Decimal("3.50")},
    )

    assert repository.run is not None
    assert repository.run.gold_metrics == (
        ("accepted_records", "3"),
        ("average_order_quantity", "3.50"),
    )


def _run(dataset_id: str, state: QualityState) -> QualityRun:
    """Build small dashboard run records for a shared run id."""
    return QualityRun(
        run_id="run-shared",
        dataset_id=dataset_id,
        state=state,
        evaluated_at=datetime(2025, 1, 1, tzinfo=UTC),
        input_records=1,
        valid_records=1,
        invalid_records=0,
        duplicate_event_ids=0,
    )


def _incident(dataset_id: str, status: IncidentStatus) -> Incident:
    """Build dashboard incident rows sharing a run id across datasets."""
    timestamp = datetime(2025, 1, 1, tzinfo=UTC)
    return Incident(
        incident_id=f"incident-{dataset_id}",
        run_id="run-shared",
        dataset_id=dataset_id,
        rule="schema",
        severity="error",
        action="inspect",
        owner="quality",
        observed="invalid",
        expected="valid",
        evidence=("sample",),
        status=status,
        false_positive=False,
        first_seen=timestamp,
        last_seen=timestamp,
        resolved_at=None,
    )


def test_state_filter_matches_run_and_dataset_and_counts_only_filtered_active() -> None:
    """Same run id in another dataset is excluded from rows and active count."""
    runs = [_run("orders", QualityState.FAILED), _run("payments", QualityState.HEALTHY)]
    incidents = [
        _incident("orders", IncidentStatus.OPEN),
        _incident("payments", IncidentStatus.OPEN),
    ]
    matching_runs = [run for run in runs if run.state is QualityState.FAILED]

    filtered = filter_incidents_for_runs(
        incidents,
        matching_runs,
        selected_run="Todas",
        selected_dataset="Todos",
        selected_state="failed",
    )

    assert [incident.dataset_id for incident in filtered] == ["orders"]
    assert count_active_incidents(filtered) == 1


def test_dashboard_cli_disables_streamlit_telemetry(monkeypatch: pytest.MonkeyPatch) -> None:
    """The child Streamlit process explicitly disables usage statistics."""
    subprocess_mock = Mock(return_value=SimpleNamespace(returncode=0))
    monkeypatch.setattr("dataops_ai.cli.subprocess.run", subprocess_mock)

    assert _run_dashboard("127.0.0.1", 8501, "/tmp/incidents.sqlite3") == 0

    command = subprocess_mock.call_args.args[0]
    assert "--browser.gatherUsageStats" in command
    assert command[command.index("--browser.gatherUsageStats") + 1] == "false"
