"""Experimento sintético com verdade de referência fora do detector."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from time import perf_counter

from dataops_ai.application.incidents.service import persist_quality_result
from dataops_ai.application.quality.evaluate import evaluate_quality
from dataops_ai.domain.contracts import DatasetName
from dataops_ai.domain.quality import (
    NumericRange,
    QualityPolicy,
    RuleSeverity,
    RuleSpec,
    Threshold,
    VolumeBounds,
)
from dataops_ai.infrastructure.generation import Scenario, generate_dataset, write_generation
from dataops_ai.infrastructure.incidents import SqlAlchemyIncidentRepository
from dataops_ai.infrastructure.ingestion.batch import BatchLedger, read_observed

CLOCK = datetime(2025, 1, 1, 1, tzinfo=UTC)


def experiment_policy(dataset: DatasetName, expected_records: int) -> QualityPolicy:
    """Define limites exclusivos deste experimento, sem observar seu manifesto."""

    def rule(name: str, threshold: Threshold) -> RuleSpec:
        return RuleSpec(name, threshold, RuleSeverity.ERROR, "investigar fixture", "laboratório")

    amount_field = "amount" if dataset is DatasetName.PAYMENTS else "unit_price"
    return QualityPolicy(
        dataset,
        (
            rule("schema", None),
            rule("volume", VolumeBounds(expected_records, expected_records)),
            rule("freshness", timedelta(hours=2)),
            rule("ingestion_lag", timedelta(minutes=5)),
            rule("uniqueness:event_id", Decimal(1)),
            rule(f"range:{amount_field}", NumericRange(Decimal(0), Decimal(100000))),
        ),
    )


def evaluate_batch(
    path: Path,
    run_id: str,
    dataset: DatasetName,
    repository: SqlAlchemyIncidentRepository,
    *,
    evaluated_at: datetime,
    expected_records: int,
) -> dict[str, object]:
    """Caminho operacional: avalia entrada e persiste sem acesso a rótulos."""
    result = evaluate_quality(
        read_observed(path, dataset.value, run_id),
        experiment_policy(dataset, expected_records),
        run_id=run_id,
        evaluated_at=evaluated_at,
    )
    persist_quality_result(result, repository, evaluated_at=evaluated_at)
    return {
        "run_id": run_id,
        "dataset_id": dataset.value,
        "state": result.state.value,
        "detected": bool(result.violations),
        "rules": sorted(v.rule for v in result.violations),
    }


def run_experiment(
    output: Path,
    repository: SqlAlchemyIncidentRepository,
    *,
    destination_id: str,
    seed: int = 42,
    records: int = 4,
) -> dict[str, object]:
    """Executa 33 unidades cenário/dataset, mede resultados e replay incremental."""
    if not destination_id.strip():
        raise ValueError("identidade do destino é obrigatória para recibos")
    if records < 4:
        raise ValueError("experimento exige pelo menos 4 registros para testar queda de volume")
    start = perf_counter()
    output.mkdir(parents=True, exist_ok=True)
    ledger = BatchLedger(output / "receipts.sqlite3")
    units: list[dict[str, object]] = []
    matrix = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
    processed = 0
    skipped = 0
    try:
        for scenario in Scenario:
            for dataset in DatasetName:
                generated = generate_dataset(seed, scenario, records, (dataset,))
                path, manifest = write_generation(generated, output / generated.run_id)
                # O detector termina antes da leitura da verdade do experimento.
                context = (
                    f"v1:{generated.run_id}:{dataset.value}:{records}:"
                    f"{CLOCK.isoformat()}:{destination_id}"
                )

                def effect(
                    selected_path: Path = path,
                    selected_run: str = generated.run_id,
                    selected_dataset: DatasetName = dataset,
                ) -> None:
                    evaluate_batch(
                        selected_path,
                        selected_run,
                        selected_dataset,
                        repository,
                        evaluated_at=CLOCK,
                        expected_records=records,
                    )

                is_new = ledger.process(path, context, CLOCK, effect)
                processed += int(is_new)
                skipped += int(not is_new)
                runs = [
                    run
                    for run in repository.list_runs(dataset_id=dataset.value, limit=5000)
                    if run.run_id == generated.run_id
                ]
                incidents = repository.list_incidents(
                    run_id=generated.run_id, dataset_id=dataset.value
                )
                result: dict[str, object] = {
                    "run_id": generated.run_id,
                    "dataset_id": dataset.value,
                    "state": runs[0].state.value,
                    "detected": bool(incidents),
                    "rules": sorted(i.rule for i in incidents),
                }
                expected_rows = [json.loads(line) for line in manifest.read_text().splitlines()]
                expected = any(row["expected_incident_type"] != "none" for row in expected_rows)
                detected = bool(result["detected"])
                cell = (
                    "TP"
                    if expected and detected
                    else "FN"
                    if expected
                    else "FP"
                    if detected
                    else "TN"
                )
                matrix[cell] += 1
                units.append(
                    {**result, "scenario": scenario.value, "expected": expected, "cell": cell}
                )
        report: dict[str, object] = {
            "seed": seed,
            "clock_utc": CLOCK.isoformat(),
            "records_per_dataset": records,
            "granularity": "uma decisão binária por cenário/dataset; qualquer violação é detecção",
            "expected_mapping": "manifesto esperado != none; detector não recebe manifesto",
            "matrix": matrix,
            "units": units,
            "processed_batches": processed,
            "skipped_batches": skipped,
            "elapsed_seconds": perf_counter() - start,
            "timing_scope": "duração local do experimento; não é latência de detecção em produção",
        }
        (output / "results.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        )
        return report
    finally:
        ledger.close()
