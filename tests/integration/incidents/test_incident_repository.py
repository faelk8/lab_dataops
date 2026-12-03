"""Persistence, replay, filter, and annotation invariants for incident storage."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from dataops_ai.application.incidents.service import persist_quality_result
from dataops_ai.application.quality.evaluate import QualityResult, evaluate_quality
from dataops_ai.domain.contracts import DatasetName
from dataops_ai.domain.incidents.models import IncidentAction, QualityRun, QualityState
from dataops_ai.domain.quality import QualityPolicy, RuleSeverity, RuleSpec
from dataops_ai.infrastructure.generation import Scenario, generate_dataset
from dataops_ai.infrastructure.incidents import SqlAlchemyIncidentRepository


def make_result(
    *, run_id: str = "run-quality-1", scenario: Scenario = Scenario.NULLS_OUT_OF_CONTRACT
) -> QualityResult:
    """Build a deterministic quality evaluation with one schema violation."""
    generated = generate_dataset(
        seed=17,
        scenario=scenario,
        records_per_dataset=2,
        datasets=(DatasetName.ORDERS,),
    )
    policy = QualityPolicy(
        DatasetName.ORDERS,
        (
            RuleSpec(
                "schema",
                None,
                RuleSeverity.ERROR,
                "quarantine invalid records",
                "data-quality",
            ),
        ),
    )
    return evaluate_quality(
        generated.input_records,
        policy,
        evaluated_at=datetime(2025, 1, 10, tzinfo=UTC),
        run_id=run_id,
    )


def test_replay_is_idempotent_and_separate_runs_keep_history(
    incident_repository: SqlAlchemyIncidentRepository,
) -> None:
    """The same run retains one rule incident while a new run stays separate."""
    evaluated_at = datetime(2025, 1, 10, tzinfo=UTC)
    result = make_result()
    first = persist_quality_result(result, incident_repository, evaluated_at=evaluated_at)
    replay = persist_quality_result(
        result, incident_repository, evaluated_at=evaluated_at + timedelta(minutes=2)
    )
    other_run = replace(result, run_id="run-quality-2")
    second = persist_quality_result(other_run, incident_repository, evaluated_at=evaluated_at)

    assert len(first) == len(replay) == len(second) == 1
    assert len(incident_repository.list_runs()) == 2
    incidents = incident_repository.list_incidents()
    assert len(incidents) == 2
    same_run = [item for item in incidents if item.run_id == result.run_id]
    assert len(same_run) == 1
    assert same_run[0].first_seen == evaluated_at
    assert same_run[0].last_seen == evaluated_at + timedelta(minutes=2)


def test_unknown_snapshot_persists_even_when_there_are_no_incidents(
    incident_repository: SqlAlchemyIncidentRepository,
) -> None:
    """No measurement creates an UNKNOWN run row even without a violation row."""
    from datetime import datetime

    from dataops_ai.application.quality.evaluate import evaluate_quality

    policy = QualityPolicy(
        DatasetName.ORDERS,
        (RuleSpec("schema", None, RuleSeverity.ERROR, "inspect", "quality"),),
    )
    result = evaluate_quality(
        [],
        policy,
        evaluated_at=datetime(2025, 1, 10, tzinfo=UTC),
        run_id="run-empty",
    )
    assert result.state.value == QualityState.UNKNOWN.value
    result = replace(
        result,
        unknown_reasons=("token=not-for-storage contact rafael@example.com",),
    )

    persist_quality_result(
        result, incident_repository, evaluated_at=datetime(2025, 1, 10, tzinfo=UTC)
    )

    runs = incident_repository.list_runs(state="unknown")
    assert len(runs) == 1
    assert runs[0].run_id == "run-empty"
    assert runs[0].unknown_reasons
    assert "not-for-storage" not in runs[0].unknown_reasons[0]
    assert "rafael@example.com" not in runs[0].unknown_reasons[0]
    assert "[REDACTED_EMAIL]" in runs[0].unknown_reasons[0]
    assert not incident_repository.list_incidents(run_id="run-empty")


def test_every_quality_state_is_stored_without_incident_rows(
    incident_repository: SqlAlchemyIncidentRepository,
) -> None:
    """Health status remains distinct even when a snapshot has no violations."""
    evaluated_at = datetime(2025, 1, 10, tzinfo=UTC)
    for index, state in enumerate(QualityState):
        incident_repository.record_evaluation(
            QualityRun(
                run_id=f"run-state-{index}",
                dataset_id="orders",
                state=state,
                evaluated_at=evaluated_at,
                input_records=0,
                valid_records=0,
                invalid_records=0,
                duplicate_event_ids=0,
            ),
            (),
        )

    assert {run.state for run in incident_repository.list_runs()} == set(QualityState)


def test_annotations_change_operational_state_not_original_evidence(
    incident_repository: SqlAlchemyIncidentRepository,
) -> None:
    """Human actions are append-only and leave the original violation untouched."""
    evaluated_at = datetime(2025, 1, 10, tzinfo=UTC)
    result = make_result()
    persist_quality_result(result, incident_repository, evaluated_at=evaluated_at)
    original = incident_repository.list_incidents()[0]
    annotation_time = evaluated_at + timedelta(hours=1)
    for action in (IncidentAction.ACKNOWLEDGE, IncidentAction.FALSE_POSITIVE):
        incident_repository.annotate(
            original.incident_id,
            action,
            "local-operator",
            "revisado manualmente",
            annotation_time,
        )
    current = incident_repository.get_incident(original.incident_id)

    assert current is not None
    assert current.status.value == "acknowledged"
    assert current.false_positive
    assert current.observed == original.observed
    assert current.expected == original.expected
    assert current.evidence == original.evidence
    assert current.first_seen == original.first_seen
    annotations = incident_repository.list_annotations(original.incident_id)
    assert [item.action for item in annotations] == [
        IncidentAction.ACKNOWLEDGE,
        IncidentAction.FALSE_POSITIVE,
    ]
    incident_repository.annotate(
        original.incident_id,
        IncidentAction.RESOLVE,
        "local-operator",
        "resolvido no laboratório",
        annotation_time + timedelta(minutes=5),
    )
    resolved = incident_repository.get_incident(original.incident_id)
    assert resolved is not None
    assert resolved.status.value == "resolved"
    assert resolved.resolved_at == annotation_time + timedelta(minutes=5)
    assert resolved.evidence == original.evidence


def test_database_can_be_reopened_without_losing_persisted_state(
    incident_repository: SqlAlchemyIncidentRepository,
) -> None:
    """A new engine and session factory can read the committed SQLite snapshot."""
    from dataops_ai.infrastructure.incidents import get_database
    from dataops_ai.infrastructure.incidents.migrations import upgrade_database

    result = make_result()
    persist_quality_result(
        result,
        incident_repository,
        evaluated_at=datetime(2025, 1, 10, tzinfo=UTC),
    )
    get_database().engine.dispose()
    get_database.cache_clear()
    reopened_database = get_database()
    upgrade_database(reopened_database)
    reopened_repository = SqlAlchemyIncidentRepository(reopened_database)

    assert [run.run_id for run in reopened_repository.list_runs()] == [result.run_id]
    assert len(reopened_repository.list_incidents(run_id=result.run_id)) == 1
    reopened_database.engine.dispose()


def test_evidence_is_sanitized_and_queries_are_bounded(
    incident_repository: SqlAlchemyIncidentRepository,
) -> None:
    """Secret-like text and contact details do not survive repository writes."""
    result = make_result()
    violation = replace(
        result.violations[0],
        observed="token=top-secret contact rafael@example.com",
        evidence=("Bearer abc123", "api_key=local-secret"),
    )
    result = replace(result, violations=(violation,))
    persist_quality_result(
        result, incident_repository, evaluated_at=datetime(2025, 1, 10, tzinfo=UTC)
    )
    incident = incident_repository.list_incidents()[0]

    assert "top-secret" not in incident.observed
    assert "rafael@example.com" not in incident.observed
    assert "abc123" not in " ".join(incident.evidence)
    assert "local-secret" not in " ".join(incident.evidence)
    assert "[REDACTED_EMAIL]" in incident.observed
    with pytest.raises(ValueError, match="limit"):
        incident_repository.list_incidents(limit=0)
