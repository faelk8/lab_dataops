"""Casos de qualidade, freshness, reconciliação e replay."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from dataops_ai.application.quality import (
    QualityEvaluationError,
    QualityState,
    evaluate_quality,
)
from dataops_ai.domain.contracts import DatasetName
from dataops_ai.domain.quality import (
    NumericRange,
    QualityPolicy,
    RuleSeverity,
    RuleSpec,
    VolumeBounds,
)
from dataops_ai.infrastructure.generation import Scenario, generate_dataset


def _rule(
    name: str,
    threshold: object,
    severity: RuleSeverity = RuleSeverity.ERROR,
) -> RuleSpec:
    """Cria regra explicitamente responsável e acionável."""
    return RuleSpec(name, threshold, severity, "quarantine", "dataops")


def _orders_policy(*rules: RuleSpec) -> QualityPolicy:
    """Monta política de pedidos com schema obrigatório."""
    schema = _rule("schema", None)
    return QualityPolicy(DatasetName.ORDERS, (schema, *rules))


def _now() -> datetime:
    """Relógio determinístico próximo às fixtures do gerador."""
    return datetime(2025, 1, 1, 1, tzinfo=UTC)


def test_normal_batch_is_healthy_and_repeatable_by_run() -> None:
    """Mesmo input e relógio repetem resultado e métricas sem acumular."""
    generated = generate_dataset(seed=43, records_per_dataset=2)
    orders = [event for event in generated.input_records if event["dataset_id"] == "orders"]
    policy = _orders_policy(
        _rule("volume", VolumeBounds(2, 2)),
        _rule("freshness", timedelta(hours=2)),
        _rule("ingestion_lag", timedelta(minutes=2)),
        _rule("uniqueness:order_id", Decimal("0")),
        _rule("null_rate:unit_price", 0.0),
        _rule("range:quantity", NumericRange(Decimal("1"), Decimal("8"))),
        _rule("consistency:run_id", None),
    )

    first = evaluate_quality(orders, policy, evaluated_at=_now(), run_id=generated.run_id)
    second = evaluate_quality(orders, policy, evaluated_at=_now(), run_id=generated.run_id)

    assert first.state is QualityState.HEALTHY
    assert first == second
    assert first.metrics.input_records == first.metrics.contract_valid_records == 2
    assert first.metrics.duplicate_event_ids == 0
    assert first.metrics.observed_run_ids == (generated.run_id,)


def test_empty_batch_with_expected_window_fails_freshness_and_volume() -> None:
    """Zero eventos quando a janela espera dados não vira sucesso nem unknown."""
    policy = _orders_policy(
        _rule("volume", VolumeBounds(1)),
        _rule("freshness", timedelta(minutes=15)),
    )

    result = evaluate_quality([], policy, evaluated_at=_now(), run_id="run-outage")

    assert result.state is QualityState.FAILED
    assert result.metrics.input_records == 0
    assert {violation.rule for violation in result.violations} == {"volume", "freshness"}
    assert result.unknown_reasons == ("schema: nenhum registro disponível para validar",)


def test_empty_batch_without_expectation_is_unknown() -> None:
    """Sem regra ou medição que declare volume esperado, ausência é desconhecida."""
    result = evaluate_quality(
        [], _orders_policy(), evaluated_at=_now(), run_id="run-no-measurement"
    )

    assert result.state is QualityState.UNKNOWN
    assert result.violations == ()
    assert result.unknown_reasons == ("schema: nenhum registro disponível para validar",)


def test_missing_evaluation_clock_is_unknown_not_technical_data_violation() -> None:
    """Relógio ausente deixa somente freshness sem evidência de medição."""
    generated = generate_dataset(seed=1, records_per_dataset=1)
    order = [event for event in generated.input_records if event["dataset_id"] == "orders"]
    policy = _orders_policy(_rule("freshness", timedelta(hours=1)))

    result = evaluate_quality(order, policy, evaluated_at=None, run_id=generated.run_id)

    assert result.state is QualityState.UNKNOWN
    assert result.violations == ()
    assert result.unknown_reasons == ("freshness: relógio de avaliação ausente",)


def test_technical_error_for_naive_clock_is_not_returned_as_data_violation() -> None:
    """Argumento inválido do avaliador sobe como erro técnico tipado."""
    with pytest.raises(QualityEvaluationError, match="timezone explícito"):
        evaluate_quality([], _orders_policy(), evaluated_at=datetime(2025, 1, 1))


def test_schema_and_completeness_violations_are_sanitized() -> None:
    """Drift e nulos falham com evidência sem expor valores do evento."""
    generated = generate_dataset(
        seed=13, scenario=Scenario.NULLS_OUT_OF_CONTRACT, records_per_dataset=1
    )
    order = [event for event in generated.input_records if event["dataset_id"] == "orders"]
    order[0]["private_value"] = "sensitive-demo"
    order[0]["customer_id"] = None
    policy = _orders_policy(
        _rule("null_rate:customer_id", 0.0),
        _rule("freshness", timedelta(hours=2)),
    )

    result = evaluate_quality(order, policy, evaluated_at=_now(), run_id=generated.run_id)

    assert result.state is QualityState.FAILED
    assert {violation.rule for violation in result.violations} == {
        "schema",
        "null_rate:customer_id",
    }
    serialized_violations = repr(result.violations)
    assert "sensitive-demo" not in serialized_violations
    assert "CUS-" not in serialized_violations
    assert all(violation.evidence for violation in result.violations)
    assert result.metrics.contract_invalid_records == 1


def test_warning_severity_degrades_and_critical_severity_fails() -> None:
    """A severidade da política determina degraded ou failed."""
    generated = generate_dataset(seed=2, records_per_dataset=1)
    orders = [event for event in generated.input_records if event["dataset_id"] == "orders"]
    warning_policy = _orders_policy(_rule("volume", VolumeBounds(2), RuleSeverity.WARNING))
    critical_policy = _orders_policy(_rule("volume", VolumeBounds(2), RuleSeverity.CRITICAL))

    warning_result = evaluate_quality(
        orders, warning_policy, evaluated_at=_now(), run_id=generated.run_id
    )
    critical_result = evaluate_quality(
        orders, critical_policy, evaluated_at=_now(), run_id=generated.run_id
    )

    assert warning_result.state is QualityState.DEGRADED
    assert critical_result.state is QualityState.FAILED


def test_consistency_rule_detects_mixed_run_ids() -> None:
    """Execução que mistura partições de run diferentes é uma violação de dados."""
    generated = generate_dataset(seed=3, records_per_dataset=2)
    orders = [event for event in generated.input_records if event["dataset_id"] == "orders"]
    orders[1]["run_id"] = "run-other"
    policy = _orders_policy(_rule("consistency:run_id", None))

    result = evaluate_quality(orders, policy, evaluated_at=_now(), run_id=generated.run_id)

    assert result.state is QualityState.FAILED
    assert "consistency:run_id" in {violation.rule for violation in result.violations}
    assert result.metrics.observed_run_ids == (generated.run_id, "run-other")


def test_duplicate_scenario_is_reconciled_without_reading_labels() -> None:
    """Duplicidade é calculada da entrada; manifesto permanece fora do avaliador."""
    generated = generate_dataset(seed=7, scenario=Scenario.DUPLICATES, records_per_dataset=1)
    orders = [event for event in generated.input_records if event["dataset_id"] == "orders"]
    policy = _orders_policy(_rule("uniqueness:order_id", 0.0))

    result = evaluate_quality(orders, policy, evaluated_at=_now(), run_id=generated.run_id)

    assert result.state is QualityState.FAILED
    assert result.metrics.input_records == 2
    assert result.metrics.contract_valid_records == 2
    assert result.metrics.duplicate_event_ids == 1
    assert any(v.rule == "uniqueness:order_id" for v in result.violations)


@pytest.mark.parametrize(
    "scenario",
    [Scenario.SCHEMA_DRIFT_ADDITIVE, Scenario.SCHEMA_DRIFT_INCOMPATIBLE],
)
def test_schema_drift_scenarios_fail_the_shared_contract(scenario: Scenario) -> None:
    """Drift aditivo e incompatível são comparados ao contrato registrado."""
    generated = generate_dataset(seed=17, scenario=scenario, records_per_dataset=1)
    orders = [event for event in generated.input_records if event["dataset_id"] == "orders"]

    result = evaluate_quality(
        orders, _orders_policy(), evaluated_at=_now(), run_id=generated.run_id
    )

    assert result.state is QualityState.FAILED
    assert "schema" in {violation.rule for violation in result.violations}


@pytest.mark.parametrize(
    ("scenario", "expected_count"),
    [(Scenario.VOLUME_SPIKE, 16), (Scenario.VOLUME_DROP, 1)],
)
def test_volume_spike_and_drop_are_bounded_by_dataset_policy(
    scenario: Scenario, expected_count: int
) -> None:
    """Picos e quedas são detectados por limites de volume configurados."""
    generated = generate_dataset(
        seed=21, scenario=scenario, records_per_dataset=4, datasets=(DatasetName.ORDERS,)
    )
    policy = _orders_policy(_rule("volume", VolumeBounds(3, 5)))

    result = evaluate_quality(
        generated.input_records, policy, evaluated_at=_now(), run_id=generated.run_id
    )

    assert result.state is QualityState.FAILED
    assert result.metrics.input_records == expected_count
    assert "volume" in {violation.rule for violation in result.violations}


def test_late_arrival_and_outlier_fail_configured_thresholds() -> None:
    """Atraso e faixa de domínio são detectados por limites explícitos."""
    late = generate_dataset(seed=8, scenario=Scenario.LATE_ARRIVAL, records_per_dataset=1)
    outlier = generate_dataset(seed=9, scenario=Scenario.OUTLIER, records_per_dataset=1)
    late_order = [event for event in late.input_records if event["dataset_id"] == "orders"]
    outlier_order = [event for event in outlier.input_records if event["dataset_id"] == "orders"]

    late_result = evaluate_quality(
        late_order,
        _orders_policy(_rule("ingestion_lag", timedelta(hours=1))),
        evaluated_at=_now(),
        run_id=late.run_id,
    )
    outlier_result = evaluate_quality(
        outlier_order,
        _orders_policy(_rule("range:unit_price", NumericRange(Decimal("1"), Decimal("10000")))),
        evaluated_at=_now(),
        run_id=outlier.run_id,
    )

    assert late_result.state is QualityState.FAILED
    assert outlier_result.state is QualityState.FAILED
    assert "ingestion_lag" in {violation.rule for violation in late_result.violations}
    assert "range:unit_price" in {violation.rule for violation in outlier_result.violations}


def test_source_outage_uses_volume_expectation_not_manifest() -> None:
    """Uma execução sem entrada falha pela política operacional configurada."""
    generated = generate_dataset(seed=19, scenario=Scenario.SOURCE_OUTAGE)
    policy = _orders_policy(
        _rule("volume", VolumeBounds(1)),
        _rule("freshness", timedelta(hours=1)),
    )

    result = evaluate_quality(
        generated.input_records,
        policy,
        evaluated_at=_now(),
        run_id=generated.run_id,
    )

    assert result.state is QualityState.FAILED
    assert all(violation.observed != "source_outage" for violation in result.violations)


def test_bad_event_mapping_is_reported_as_technical_evaluation_error() -> None:
    """Falha de tipo do chamador não é convertida em incidente de dados."""
    with pytest.raises(QualityEvaluationError, match="mapping"):
        evaluate_quality(
            [object()],  # type: ignore[list-item]
            _orders_policy(),
            evaluated_at=_now(),
        )
