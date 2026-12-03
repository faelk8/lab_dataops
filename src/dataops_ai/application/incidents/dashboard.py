"""Pure filtering helpers used by dashboard metrics and incident tables."""

from __future__ import annotations

from collections.abc import Sequence

from dataops_ai.domain.incidents.models import Incident, IncidentStatus, QualityRun


def filter_incidents_for_runs(
    incidents: Sequence[Incident],
    filtered_runs: Sequence[QualityRun],
    *,
    selected_run: str,
    selected_dataset: str,
    selected_state: str,
) -> list[Incident]:
    """Filter incidents by the matching run and dataset pair.

    Args:
        incidents: Persisted incident snapshots.
        filtered_runs: Quality runs after their selected filters.
        selected_run: Selected run id or ``"Todas"``.
        selected_dataset: Selected dataset id or ``"Todos"``.
        selected_state: Selected quality state or ``"Todos"``.

    Returns:
        Incidents matching the run and dataset dimensions.
    """
    allowed_run_datasets = {(run.run_id, run.dataset_id) for run in filtered_runs}
    return [
        incident
        for incident in incidents
        if (selected_run == "Todas" or incident.run_id == selected_run)
        and (selected_dataset == "Todos" or incident.dataset_id == selected_dataset)
        and (
            selected_state == "Todos"
            or (incident.run_id, incident.dataset_id) in allowed_run_datasets
        )
    ]


def count_active_incidents(incidents: Sequence[Incident]) -> int:
    """Count unresolved incidents in the already-filtered result set."""
    return sum(incident.status is not IncidentStatus.RESOLVED for incident in incidents)
