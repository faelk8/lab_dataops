"""Geração determinística de lotes sintéticos e rótulos de referência separados."""

from __future__ import annotations

import hashlib
import json
import random
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path

from dataops_ai.domain.contracts import CONTRACTS, DatasetName

type Scalar = str | int | bool | None
type Event = dict[str, Scalar]


class Scenario(StrEnum):
    """Cenários de demonstração suportados pelo gerador offline."""

    NORMAL = "normal"
    DUPLICATES = "duplicates"
    SCHEMA_DRIFT_ADDITIVE = "schema_drift_additive"
    SCHEMA_DRIFT_INCOMPATIBLE = "schema_drift_incompatible"
    NULLS_OUT_OF_CONTRACT = "nulls_out_of_contract"
    LATE_ARRIVAL = "late_arrival"
    SOURCE_OUTAGE = "source_outage"
    VOLUME_SPIKE = "volume_spike"
    VOLUME_DROP = "volume_drop"
    OUTLIER = "outlier"
    CORRUPTED_FILE = "corrupted_file"


@dataclass(frozen=True, slots=True)
class GenerationResult:
    """Conteúdo determinístico do lote e seu manifesto externo.

    Attributes:
        run_id: Identificador estável calculado a partir dos parâmetros.
        scenario: Cenário de geração aplicado.
        seed: Seed explícita para reproduzir os valores.
        input_records: Registros destinados ao processamento.
        manifest_records: Rótulos de referência exclusivos da validação.
        corrupt_input: Conteúdo bruto inválido em cenário de arquivo corrompido.
    """

    run_id: str
    scenario: Scenario
    seed: int
    input_records: tuple[Event, ...]
    manifest_records: tuple[Event, ...]
    corrupt_input: str | None = None


_NAMESPACE = uuid.UUID("8543a954-4a2d-4fd6-90a0-423f9a408161")
_DATASETS = tuple(DatasetName)
_SCENARIO_INCIDENT: dict[Scenario, str] = {
    Scenario.NORMAL: "none",
    Scenario.DUPLICATES: "duplicate_records",
    Scenario.SCHEMA_DRIFT_ADDITIVE: "schema_drift_additive",
    Scenario.SCHEMA_DRIFT_INCOMPATIBLE: "schema_drift_incompatible",
    Scenario.NULLS_OUT_OF_CONTRACT: "nulls_out_of_contract",
    Scenario.LATE_ARRIVAL: "late_arrival",
    Scenario.SOURCE_OUTAGE: "source_outage",
    Scenario.VOLUME_SPIKE: "volume_spike",
    Scenario.VOLUME_DROP: "volume_drop",
    Scenario.OUTLIER: "outlier",
    Scenario.CORRUPTED_FILE: "corrupted_file",
}


def generate_dataset(
    seed: int,
    scenario: Scenario = Scenario.NORMAL,
    records_per_dataset: int = 10,
    datasets: Iterable[DatasetName] = _DATASETS,
    event_start: datetime | None = None,
) -> GenerationResult:
    """Gera eventos fictícios reproduzíveis e manifesto de referência isolado.

    Args:
        seed: Seed inteira que controla os valores de negócio.
        scenario: Cenário normal ou falha que será injetada.
        records_per_dataset: Quantidade base por domínio antes da injeção.
        datasets: Domínios que serão gerados; por padrão, os três do MVP.
        event_start: Instante inicial com timezone explícito; padrão fixo UTC.

    Returns:
        Registros do lote e verdade de referência como estruturas distintas.

    Raises:
        ValueError: Se os parâmetros não forem válidos ou `event_start` for ingênuo.
    """
    selected = tuple(dict.fromkeys(datasets))
    if not selected:
        raise ValueError("selecione ao menos um dataset")
    if any(dataset not in CONTRACTS for dataset in selected):
        raise ValueError("dataset sem contrato registrado")
    if records_per_dataset < 1:
        raise ValueError("records_per_dataset deve ser maior que zero")

    initial_time = event_start or datetime(2025, 1, 1, tzinfo=UTC)
    if initial_time.tzinfo is None or initial_time.utcoffset() is None:
        raise ValueError("event_start deve conter timezone explícito")
    initial_time = initial_time.astimezone(UTC)

    run_basis = "|".join(
        (
            str(seed),
            scenario.value,
            ",".join(dataset.value for dataset in selected),
            str(records_per_dataset),
            _format_utc(initial_time),
        )
    )
    run_digest = hashlib.sha256(run_basis.encode("utf-8")).hexdigest()[:16]
    run_id = f"run-{run_digest}"
    rng = random.Random(seed)
    inputs: list[Event] = []
    manifest: list[Event] = []
    sequence = 0

    if scenario is Scenario.SOURCE_OUTAGE:
        for dataset in selected:
            event_id = _event_id(run_id, sequence)
            manifest.append(
                _manifest_row(
                    dataset,
                    run_id,
                    event_id,
                    initial_time,
                    initial_time,
                    seed,
                    _SCENARIO_INCIDENT[scenario],
                )
            )
            sequence += 1
        return GenerationResult(run_id, scenario, seed, (), tuple(manifest))

    for dataset in selected:
        count = records_per_dataset
        if scenario is Scenario.VOLUME_SPIKE:
            count *= 4
        elif scenario is Scenario.VOLUME_DROP:
            count = max(1, count // 4)

        for local_index in range(count):
            event_id = _event_id(run_id, sequence)
            event_time = initial_time + timedelta(minutes=sequence)
            ingested_at = event_time + timedelta(seconds=rng.randint(1, 60))
            observed_ingested_at = ingested_at
            event = _business_event(
                dataset, local_index, event_id, run_id, event_time, ingested_at, rng
            )
            expected_incident = _SCENARIO_INCIDENT[scenario]

            if scenario is Scenario.SCHEMA_DRIFT_ADDITIVE:
                event["schema_version"] = "1.1"
                event["campaign_code"] = f"CAMP-{local_index:04d}"
            elif scenario is Scenario.SCHEMA_DRIFT_INCOMPATIBLE:
                event["schema_version"] = "2.0"
                if "quantity" in event:
                    event["quantity"] = "unknown"
                elif "amount" in event:
                    event["amount"] = 999
                else:
                    event["active"] = "yes"
            elif scenario is Scenario.NULLS_OUT_OF_CONTRACT:
                nullable_candidate = {
                    DatasetName.ORDERS: "unit_price",
                    DatasetName.PAYMENTS: "amount",
                    DatasetName.PRODUCTS: "category",
                }[dataset]
                event[nullable_candidate] = None
            elif scenario is Scenario.LATE_ARRIVAL:
                observed_ingested_at = ingested_at + timedelta(hours=48)
                event["ingested_at"] = _format_utc(observed_ingested_at)
            elif scenario is Scenario.OUTLIER:
                if "unit_price" in event:
                    event["unit_price"] = "9999999.99"
                elif "amount" in event:
                    event["amount"] = "9999999.99"

            inputs.append(event)
            manifest.append(
                _manifest_row(
                    dataset,
                    run_id,
                    event_id,
                    event_time,
                    observed_ingested_at,
                    seed,
                    expected_incident,
                    str(event["schema_version"]),
                )
            )
            sequence += 1

    if scenario is Scenario.DUPLICATES and inputs:
        # One replay per selected domain keeps the duplicate behavior easy to inspect.
        first_by_domain: dict[str, Event] = {}
        for record in inputs:
            first_by_domain.setdefault(str(record["dataset_id"]), record)
        inputs.extend(dict(record) for record in first_by_domain.values())

    corrupt_input: str | None = None
    if scenario is Scenario.CORRUPTED_FILE:
        corrupt_input = '{"event_id":"truncated","amount": }\n'
        inputs.clear()
        manifest.clear()
        for dataset in selected:
            event_id = _event_id(run_id, sequence)
            manifest.append(
                _manifest_row(
                    dataset,
                    run_id,
                    event_id,
                    initial_time,
                    initial_time,
                    seed,
                    _SCENARIO_INCIDENT[scenario],
                )
            )
            sequence += 1

    return GenerationResult(
        run_id=run_id,
        scenario=scenario,
        seed=seed,
        input_records=tuple(inputs),
        manifest_records=tuple(manifest),
        corrupt_input=corrupt_input,
    )


def write_generation(result: GenerationResult, output_dir: Path) -> tuple[Path, Path]:
    """Grava input e manifesto em diretórios independentes e substitui a execução.

    Args:
        result: Resultado produzido por `generate_dataset`.
        output_dir: Diretório raiz para os dois artefatos separados.

    Returns:
        Caminhos do arquivo de entrada e do manifesto de referência.
    """
    input_path = output_dir / "input" / "events.jsonl"
    manifest_path = output_dir / "reference" / "manifest.jsonl"
    input_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    if result.corrupt_input is not None:
        input_content = result.corrupt_input
    else:
        input_content = _jsonl(result.input_records)
    manifest_content = _jsonl(result.manifest_records)
    _atomic_write(input_path, input_content)
    _atomic_write(manifest_path, manifest_content)
    return input_path, manifest_path


def _business_event(
    dataset: DatasetName,
    index: int,
    event_id: str,
    run_id: str,
    event_time: datetime,
    ingested_at: datetime,
    rng: random.Random,
) -> Event:
    """Monta uma linha sintética segundo um dos três contratos de negócio."""
    common: Event = {
        "dataset_id": dataset.value,
        "run_id": run_id,
        "event_id": event_id,
        "event_time": _format_utc(event_time),
        "ingested_at": _format_utc(ingested_at),
        "schema_version": CONTRACTS[dataset].schema_version,
        "synthetic": True,
    }
    cents = rng.randint(199, 50000)
    amount = f"{cents // 100}.{cents % 100:02d}"
    if dataset is DatasetName.ORDERS:
        common.update(
            {
                "order_id": f"ORD-{index:06d}",
                "customer_id": f"CUS-{rng.randint(1, 500):05d}",
                "product_id": f"PRD-{rng.randint(1, 100):05d}",
                "quantity": rng.randint(1, 8),
                "unit_price": amount,
                "currency": "BRL",
                "status": "paid",
            }
        )
    elif dataset is DatasetName.PAYMENTS:
        common.update(
            {
                "payment_id": f"PAY-{index:06d}",
                "order_id": f"ORD-{index:06d}",
                "amount": amount,
                "currency": "BRL",
                "status": "approved",
            }
        )
    else:
        common.update(
            {
                "product_id": f"PRD-{index:05d}",
                "sku": f"SKU-{index:05d}",
                "category": ("livros", "casa", "esporte", "eletrônicos")[index % 4],
                "unit_price": amount,
                "active": index % 9 != 0,
            }
        )
    return common


def _manifest_row(
    dataset: DatasetName,
    run_id: str,
    event_id: str,
    event_time: datetime,
    ingested_at: datetime,
    seed: int,
    expected_incident_type: str,
    schema_version: str | None = None,
) -> Event:
    """Cria uma linha da verdade de referência sem alterar o input do detector."""
    return {
        "dataset_id": dataset.value,
        "run_id": run_id,
        "event_id": event_id,
        "event_time": _format_utc(event_time),
        "ingested_at": _format_utc(ingested_at),
        "schema_version": schema_version or CONTRACTS[dataset].schema_version,
        "expected_incident_type": expected_incident_type,
        "seed": seed,
    }


def _event_id(run_id: str, sequence: int) -> str:
    """Calcula identificador estável de evento para a sequência desta execução."""
    return str(uuid.uuid5(_NAMESPACE, f"{run_id}:{sequence}"))


def _format_utc(value: datetime) -> str:
    """Serializa um instante timezone-aware em UTC ISO-8601 com sufixo Z."""
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _jsonl(records: Iterable[Event]) -> str:
    """Serializa registros em JSON Lines canônico e ordenado por chave."""
    return "".join(
        json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
        for record in records
    )


def _atomic_write(path: Path, content: str) -> None:
    """Substitui um artefato por gravação temporária no mesmo filesystem."""
    temporary_path = path.with_name(f".{path.name}.tmp")
    temporary_path.write_text(content, encoding="utf-8")
    temporary_path.replace(path)
