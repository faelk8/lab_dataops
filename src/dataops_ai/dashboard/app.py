"""Read-only overview with an explicit incident annotation form."""

from __future__ import annotations

import streamlit as st
from sqlalchemy import inspect

from dataops_ai.application.incidents.dashboard import (
    count_active_incidents,
    filter_incidents_for_runs,
)
from dataops_ai.application.incidents.service import annotate_incident
from dataops_ai.domain.incidents.models import IncidentAction
from dataops_ai.infrastructure.incidents import SqlAlchemyIncidentRepository, get_database


def main() -> None:
    """Render recent quality runs, filters, incident evidence, and actions."""
    st.set_page_config(page_title="DataOps AI · Incidentes", layout="wide")
    st.title("DataOps AI · qualidade e incidentes")
    database = get_database()
    if not inspect(database.engine).has_table("alembic_version"):
        st.error("Banco sem migração. Execute `dataops-ai incidents init` e atualize a página.")
        st.stop()
    repository = SqlAlchemyIncidentRepository(database)
    runs = repository.list_runs(limit=500)
    incidents = repository.list_incidents(limit=500)

    run_options = ["Todas", *sorted({run.run_id for run in runs})]
    dataset_options = ["Todos", *sorted({run.dataset_id for run in runs})]
    left, middle, right = st.columns(3)
    with left:
        selected_run = st.selectbox("Execução", run_options)
    with middle:
        selected_dataset = st.selectbox("Dataset", dataset_options)
    with right:
        selected_state = st.selectbox(
            "Estado da qualidade", ["Todos", "healthy", "degraded", "failed", "unknown"]
        )

    filtered_runs = [
        run
        for run in runs
        if (selected_run == "Todas" or run.run_id == selected_run)
        and (selected_dataset == "Todos" or run.dataset_id == selected_dataset)
        and (selected_state == "Todos" or run.state.value == selected_state)
    ]
    filtered_incidents = filter_incidents_for_runs(
        incidents,
        filtered_runs,
        selected_run=selected_run,
        selected_dataset=selected_dataset,
        selected_state=selected_state,
    )

    metric_a, metric_b, metric_c, metric_d = st.columns(4)
    metric_a.metric("Execuções no filtro", len(filtered_runs))
    metric_b.metric("Failed", sum(run.state.value == "failed" for run in filtered_runs))
    metric_c.metric("Unknown", sum(run.state.value == "unknown" for run in filtered_runs))
    metric_d.metric(
        "Incidentes ativos",
        count_active_incidents(filtered_incidents),
    )

    st.subheader("Execuções")
    if filtered_runs:
        st.dataframe(
            [
                {
                    "run_id": run.run_id,
                    "dataset": run.dataset_id,
                    "estado": run.state.value,
                    "avaliado_em_UTC": run.evaluated_at.isoformat(),
                    "entrada": run.input_records,
                    "válidos": run.valid_records,
                    "inválidos": run.invalid_records,
                    "duplicatas": run.duplicate_event_ids,
                    "unknown_reasons": "; ".join(run.unknown_reasons),
                }
                for run in filtered_runs
            ],
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.info("Nenhuma execução corresponde aos filtros.")

    st.subheader("Incidentes")
    severity_filter = st.multiselect(
        "Severidade", ["critical", "error", "warning", "info"], default=[]
    )
    status_filter = st.multiselect(
        "Estado operacional", ["open", "acknowledged", "resolved"], default=[]
    )
    if severity_filter:
        filtered_incidents = [
            item for item in filtered_incidents if item.severity in severity_filter
        ]
    if status_filter:
        filtered_incidents = [
            item for item in filtered_incidents if item.status.value in status_filter
        ]

    if filtered_incidents:
        st.dataframe(
            [
                {
                    "incident_id": item.incident_id,
                    "run_id": item.run_id,
                    "dataset": item.dataset_id,
                    "regra": item.rule,
                    "severidade": item.severity,
                    "estado": item.status.value,
                    "falso_positivo": item.false_positive,
                    "observado": item.observed,
                    "esperado": item.expected,
                    "first_seen_UTC": item.first_seen.isoformat(),
                    "last_seen_UTC": item.last_seen.isoformat(),
                }
                for item in filtered_incidents
            ],
            hide_index=True,
            use_container_width=True,
        )
        selected_incident = st.selectbox(
            "Evidência do incidente",
            filtered_incidents,
            format_func=lambda item: f"{item.incident_id[:12]} · {item.run_id} · {item.rule}",
        )
        st.caption("A evidência original é imutável; anotações são armazenadas em trilha separada.")
        st.json(
            {
                "incident_id": selected_incident.incident_id,
                "evidencias": selected_incident.evidence,
                "acao_sugerida": selected_incident.action,
                "owner": selected_incident.owner,
            }
        )
        with st.expander("Registrar ação humana"), st.form("incident_annotation"):
            action = st.selectbox("Ação", [item.value for item in IncidentAction])
            actor = st.text_input("Responsável", value="operador local")
            note = st.text_input("Nota (opcional)")
            submitted = st.form_submit_button("Salvar anotação")
            if submitted:
                try:
                    annotate_incident(
                        repository,
                        selected_incident.incident_id,
                        IncidentAction(action),
                        actor=actor,
                        note=note or None,
                    )
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.rerun()
        annotations = repository.list_annotations(selected_incident.incident_id)
        if annotations:
            st.caption("Auditoria de ações")
            st.json(
                [
                    {
                        "action": item.action.value,
                        "actor": item.actor,
                        "note": item.note,
                        "created_at_UTC": item.created_at.isoformat(),
                    }
                    for item in annotations
                ]
            )
    else:
        st.info("Nenhum incidente corresponde aos filtros.")

    selected_runs = [run for run in filtered_runs if run.gold_metrics]
    if selected_runs:
        with st.expander("Métricas Gold observadas"):
            st.json(
                [
                    {
                        "run_id": run.run_id,
                        "dataset": run.dataset_id,
                        **dict(run.gold_metrics),
                    }
                    for run in selected_runs
                ]
            )


if __name__ == "__main__":
    main()
