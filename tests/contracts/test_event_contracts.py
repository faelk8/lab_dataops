"""Testes dos contratos versionados e limites de schema/UTC."""

from __future__ import annotations

from dataops_ai.domain.contracts import CONTRACTS, DatasetName, validate_event
from dataops_ai.infrastructure.generation import Scenario, generate_dataset


def test_normal_events_satisfy_their_domain_contracts() -> None:
    """Os três domínios geram eventos válidos na versão contratada."""
    result = generate_dataset(seed=17, records_per_dataset=2)

    for event in result.input_records:
        dataset = DatasetName(str(event["dataset_id"]))
        assert validate_event(event, CONTRACTS[dataset]) == ()


def test_contract_rejects_extra_fields_and_unregistered_schema_version() -> None:
    """Drift aditivo é explícito até haver contrato compatível registrado."""
    event = generate_dataset(seed=17, records_per_dataset=1).input_records[0]
    dataset = DatasetName(str(event["dataset_id"]))
    drifted = {**event, "schema_version": "1.1", "campaign_code": "PROMO-1"}

    violations = validate_event(drifted, CONTRACTS[dataset])

    assert {(violation.field, violation.rule) for violation in violations} == {
        ("schema_version", "version"),
        ("campaign_code", "additional"),
    }


def test_contract_rejects_incompatible_type_and_boolean_as_integer() -> None:
    """Valores booleanos não passam como inteiros em contrato Python."""
    event = generate_dataset(seed=17, records_per_dataset=1).input_records[0]
    order_contract = CONTRACTS[DatasetName.ORDERS]
    invalid_event = {**event, "dataset_id": "orders", "quantity": True}

    violations = validate_event(invalid_event, order_contract)

    assert any(
        violation.field == "quantity" and violation.rule == "type" for violation in violations
    )


def test_contract_requires_real_utc_timestamp_not_only_a_z_suffix() -> None:
    """Timestamp inválido e timestamp com offset local são recusados."""
    event = generate_dataset(seed=17, records_per_dataset=1).input_records[0]
    contract = CONTRACTS[DatasetName(str(event["dataset_id"]))]

    bad_calendar = {**event, "event_time": "2025-02-30T00:00:00Z"}
    non_utc_offset = {**event, "ingested_at": "2025-01-01T01:00:00+01:00"}

    assert any(
        v.field == "event_time" and v.rule == "type" for v in validate_event(bad_calendar, contract)
    )
    assert any(
        v.field == "ingested_at" and v.rule == "type"
        for v in validate_event(non_utc_offset, contract)
    )


def test_contract_has_no_nullable_business_fields() -> None:
    """Valores nulos intencionalmente injetados falham em campos obrigatórios."""
    result = generate_dataset(
        seed=17, scenario=Scenario.NULLS_OUT_OF_CONTRACT, records_per_dataset=1
    )

    violations = [
        violation
        for event in result.input_records
        for violation in validate_event(event, CONTRACTS[DatasetName(str(event["dataset_id"]))])
    ]

    assert {(v.field, v.rule) for v in violations} == {
        ("unit_price", "not_null"),
        ("amount", "not_null"),
        ("category", "not_null"),
    }
