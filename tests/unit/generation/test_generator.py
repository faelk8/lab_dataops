"""Testes de reprodutibilidade, injeção e idempotência do gerador."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import pytest

from dataops_ai.infrastructure.generation import Scenario, generate_dataset, write_generation


def test_same_seed_and_parameters_generate_identical_artifacts() -> None:
    """Seed e parâmetros repetidos preservam todo o conteúdo e o run_id."""
    first = generate_dataset(seed=23, records_per_dataset=2)
    second = generate_dataset(seed=23, records_per_dataset=2)

    assert first == second


def test_same_seed_writes_byte_identical_files_to_independent_directories(tmp_path: Path) -> None:
    """Gerações independentes com os mesmos parâmetros resultam nos mesmos bytes."""
    result_a = generate_dataset(seed=24, records_per_dataset=2)
    result_b = generate_dataset(seed=24, records_per_dataset=2)
    paths_a = write_generation(result_a, tmp_path / "first")
    paths_b = write_generation(result_b, tmp_path / "second")

    assert tuple(path.read_bytes() for path in paths_a) == tuple(
        path.read_bytes() for path in paths_b
    )


def test_manifest_is_separate_and_has_expected_reference_fields() -> None:
    """O input não contém rótulos e o manifesto contém o contrato de experimento."""
    result = generate_dataset(seed=23, records_per_dataset=2)
    required = {
        "dataset_id",
        "run_id",
        "event_id",
        "event_time",
        "ingested_at",
        "schema_version",
        "expected_incident_type",
        "seed",
    }

    assert result.manifest_records
    assert all(required <= reference.keys() for reference in result.manifest_records)
    assert all(
        "expected_incident_type" not in event and "seed" not in event
        for event in result.input_records
    )
    assert all(reference["seed"] == 23 for reference in result.manifest_records)


def test_duplicate_scenario_duplicates_input_event_ids_not_reference_rows() -> None:
    """Duplicatas entram no input e a verdade de referência fica única por evento."""
    result = generate_dataset(seed=23, scenario=Scenario.DUPLICATES, records_per_dataset=2)
    input_ids = [str(event["event_id"]) for event in result.input_records]
    reference_ids = [str(event["event_id"]) for event in result.manifest_records]

    assert len(input_ids) == 9
    assert sum(count > 1 for count in Counter(input_ids).values()) == 3
    assert len(reference_ids) == 6
    assert len(set(reference_ids)) == 6


@pytest.mark.parametrize(
    ("scenario", "field", "expected"),
    [
        (Scenario.SCHEMA_DRIFT_ADDITIVE, "schema_version", "1.1"),
        (Scenario.SCHEMA_DRIFT_INCOMPATIBLE, "schema_version", "2.0"),
        (Scenario.LATE_ARRIVAL, "ingested_at", "2025-01-03"),
        (Scenario.OUTLIER, "price", "9999999.99"),
    ],
)
def test_injected_scenarios_change_observed_input(
    scenario: Scenario, field: str, expected: str
) -> None:
    """Cada cenário aplica mudança observável na entrada do detector."""
    result = generate_dataset(seed=29, scenario=scenario, records_per_dataset=2)

    assert result.input_records
    if field == "price":
        values = [event.get("unit_price", event.get("amount")) for event in result.input_records]
    else:
        values = [event[field] for event in result.input_records]
    assert all(str(value).startswith(expected) for value in values)
    assert all(
        reference["expected_incident_type"] != "none" for reference in result.manifest_records
    )


def test_late_arrival_timestamp_matches_between_input_and_separate_manifest() -> None:
    """O manifesto descreve o mesmo instante observado sem expor labels no input."""
    result = generate_dataset(seed=29, scenario=Scenario.LATE_ARRIVAL, records_per_dataset=1)
    input_by_id = {event["event_id"]: event for event in result.input_records}

    for reference in result.manifest_records:
        event = input_by_id[reference["event_id"]]
        assert event["ingested_at"] == reference["ingested_at"]
        assert reference["expected_incident_type"] == "late_arrival"
        assert "expected_incident_type" not in event


def test_source_outage_has_no_input_but_keeps_reference_labels() -> None:
    """A falta de chegada é representada sem fabricar uma linha de entrada."""
    result = generate_dataset(seed=23, scenario=Scenario.SOURCE_OUTAGE)

    assert result.input_records == ()
    assert {reference["expected_incident_type"] for reference in result.manifest_records} == {
        "source_outage"
    }
    assert len(result.manifest_records) == 3


def test_volume_scenarios_change_record_count_deterministically() -> None:
    """Picos e quedas alteram o volume conforme regra reproduzível."""
    spike = generate_dataset(seed=23, scenario=Scenario.VOLUME_SPIKE, records_per_dataset=2)
    drop = generate_dataset(seed=23, scenario=Scenario.VOLUME_DROP, records_per_dataset=2)

    assert len(spike.input_records) == 24
    assert len(drop.input_records) == 3


def test_corrupted_file_is_invalid_json_and_has_reference_manifest() -> None:
    """A corrupção é uma linha inválida isolada do manifesto que descreve a falha."""
    result = generate_dataset(seed=23, scenario=Scenario.CORRUPTED_FILE, records_per_dataset=1)

    assert result.input_records == ()
    assert result.corrupt_input is not None
    with pytest.raises(json.JSONDecodeError):
        json.loads(result.corrupt_input)
    assert len(result.manifest_records) == 3


def test_event_start_must_be_timezone_aware() -> None:
    """O gerador rejeita relógio ingênuo para impedir ambiguidade de fuso."""
    with pytest.raises(ValueError, match="timezone explícito"):
        generate_dataset(seed=23, event_start=datetime(2025, 1, 1))


def test_write_generation_replaces_files_without_accumulating_records(tmp_path: Path) -> None:
    """Replays no mesmo run_id sobrescrevem os dois arquivos idempotentemente."""
    result = generate_dataset(seed=31, records_per_dataset=2)
    first_paths = write_generation(result, tmp_path)
    first_content = tuple(path.read_bytes() for path in first_paths)
    second_paths = write_generation(result, tmp_path)

    assert first_paths == second_paths
    assert tuple(path.read_bytes() for path in second_paths) == first_content
    assert first_paths[0].parent.name == "input"
    assert first_paths[1].parent.name == "reference"
