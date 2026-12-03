"""Interface de linha de comando do laboratório."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import inspect

from dataops_ai import __version__
from dataops_ai.application.incidents.service import annotate_incident, persist_quality_result
from dataops_ai.application.quality.evaluate import QualityResult, evaluate_quality
from dataops_ai.application.quality.policy_config import load_policy
from dataops_ai.domain.contracts import DatasetName
from dataops_ai.domain.incidents.models import IncidentAction
from dataops_ai.infrastructure.generation import Scenario, generate_dataset, write_generation
from dataops_ai.infrastructure.incidents import SqlAlchemyIncidentRepository, get_database
from dataops_ai.infrastructure.incidents.migrations import upgrade_database


def _parser() -> argparse.ArgumentParser:
    """Cria o parser da CLI.

    Returns:
        Parser configurado com os comandos disponíveis.
    """
    parser = argparse.ArgumentParser(prog="dataops-ai")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("healthcheck", help="Confirma que o processo pode responder localmente.")
    experiment = commands.add_parser("experiment", help="Executa experimento sintético offline.")
    experiment.add_argument("--output-dir", type=Path, default=Path("data/experiments/local"))
    experiment.add_argument("--seed", type=int, default=42)
    experiment.add_argument("--records-per-dataset", type=int, default=4)
    experiment.add_argument("--database", type=Path, default=None)
    experiment.add_argument("--spark", action="store_true", help="Materializa e importa Gold real.")
    generate = commands.add_parser("generate", help="Gera eventos sintéticos e manifesto separado.")
    generate.add_argument("--seed", type=int, default=42, help="Seed determinística (padrão: 42).")
    generate.add_argument(
        "--scenario",
        choices=[scenario.value for scenario in Scenario],
        default=Scenario.NORMAL.value,
        help="Cenário de falha controlada (padrão: normal).",
    )
    generate.add_argument(
        "--dataset",
        choices=["all", *(dataset.value for dataset in DatasetName)],
        default="all",
        help="Domínio a gerar, ou all para os três (padrão: all).",
    )
    generate.add_argument(
        "--records-per-dataset",
        type=int,
        default=10,
        help="Quantidade base por domínio antes da injeção (padrão: 10).",
    )
    generate.add_argument(
        "--event-start",
        type=_parse_datetime,
        default=None,
        help="Instante inicial ISO-8601 com timezone; padrão: 2025-01-01T00:00:00Z.",
    )
    generate.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/runs"),
        help="Diretório raiz de execuções (padrão: data/runs).",
    )
    evaluate = commands.add_parser(
        "evaluate", help="Avalia apenas eventos observados com política JSON explícita."
    )
    evaluate.add_argument("--input", type=Path, required=True, help="JSONL observado.")
    evaluate.add_argument("--policy", type=Path, required=True, help="Política JSON por dataset.")
    evaluate.add_argument("--evaluated-at", type=_parse_datetime, required=True)
    evaluate.add_argument("--run-id", help="Identificador explícito, necessário para lote vazio.")
    evaluate.add_argument("--gold-json", type=Path, help="Métricas Gold observadas em objeto JSON.")
    evaluate.add_argument("--database", type=Path, default=None)
    incidents = commands.add_parser("incidents", help="Armazena e consulta incidentes locais.")
    incident_commands = incidents.add_subparsers(dest="incident_command", required=True)
    initialize = incident_commands.add_parser("init", help="Aplica migrações SQLite locais.")
    initialize.add_argument("--database", type=Path, default=None)
    listing = incident_commands.add_parser("list", help="Lista incidentes persistidos.")
    listing.add_argument("--database", type=Path, default=None)
    listing.add_argument("--run-id")
    listing.add_argument("--dataset")
    listing.add_argument("--status", choices=("open", "acknowledged", "resolved"))
    listing.add_argument("--severity", choices=("info", "warning", "error", "critical"))
    listing.add_argument("--limit", type=int, default=100)
    annotation = incident_commands.add_parser("annotate", help="Registra ação humana auditável.")
    annotation.add_argument("--database", type=Path, default=None)
    annotation.add_argument("--incident-id", required=True)
    annotation.add_argument(
        "--action", choices=[item.value for item in IncidentAction], required=True
    )
    annotation.add_argument("--actor", required=True)
    annotation.add_argument("--note")
    dashboard = incident_commands.add_parser("dashboard", help="Inicia painel Streamlit local.")
    dashboard.add_argument("--database", type=Path, default=None)
    dashboard.add_argument("--host", default="127.0.0.1")
    dashboard.add_argument("--port", type=int, default=8501)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Executa a CLI do laboratório.

    Args:
        argv: Argumentos explícitos, ou `None` para usar os argumentos do processo.

    Returns:
        Código de saída compatível com o shell.
    """
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "healthcheck":
        return 0
    if args.command == "experiment":
        from dataops_ai.application.experiments.runner import run_experiment

        try:
            database = _use_database(args.database)
            upgrade_database(database)
            experiment_result = run_experiment(
                args.output_dir,
                SqlAlchemyIncidentRepository(database),
                destination_id=str(database.url),
                seed=args.seed,
                records=args.records_per_dataset,
            )
        except (OSError, ValueError) as error:
            parser.error(str(error))
        try:
            if args.spark:
                from dataops_ai.application.experiments.runner import CLOCK, experiment_policy
                from dataops_ai.infrastructure.ingestion.batch import read_observed
                from dataops_ai.infrastructure.pipelines.gold import read_gold
                from dataops_ai.infrastructure.pipelines.local_run import run_local_pipeline

                generated = generate_dataset(args.seed, Scenario.NORMAL, args.records_per_dataset)
                input_path, _ = write_generation(generated, args.output_dir / "spark-input")
                warehouse = run_local_pipeline(input_path, args.output_dir / "spark")
                for dataset in DatasetName:
                    quality = evaluate_quality(
                        read_observed(input_path, dataset.value, generated.run_id),
                        experiment_policy(dataset, args.records_per_dataset),
                        evaluated_at=CLOCK,
                        run_id=generated.run_id,
                    )
                    persist_quality_result(
                        quality,
                        SqlAlchemyIncidentRepository(database),
                        evaluated_at=CLOCK,
                        gold_metrics=read_gold(
                            warehouse, run_id=generated.run_id, dataset_id=dataset.value
                        ),
                    )
                experiment_result["spark_warehouse"] = str(warehouse)
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
            parser.error(str(error))
        print(
            json.dumps({key: value for key, value in experiment_result.items() if key != "units"})
        )
        return 0
    if args.command == "generate":
        datasets = tuple(DatasetName) if args.dataset == "all" else (DatasetName(args.dataset),)
        try:
            result = generate_dataset(
                seed=args.seed,
                scenario=Scenario(args.scenario),
                records_per_dataset=args.records_per_dataset,
                datasets=datasets,
                event_start=args.event_start,
            )
        except ValueError as error:
            parser.error(str(error))
        input_path, manifest_path = write_generation(result, args.output_dir / result.run_id)
        print(f"run_id: {result.run_id}")
        print(f"eventos de entrada: {len(result.input_records)}")
        print(f"rótulos de referência: {len(result.manifest_records)}")
        print(f"entrada: {input_path}")
        print(f"manifesto: {manifest_path}")
        return 0
    if args.command == "evaluate":
        try:
            quality_result = _evaluate_file(args.input, args.policy, args.evaluated_at, args.run_id)
            gold_metrics = _read_metrics(args.gold_json) if args.gold_json else None
            repository = _repository(args.database)
            incidents_saved = persist_quality_result(
                quality_result,
                repository,
                evaluated_at=args.evaluated_at,
                gold_metrics=gold_metrics,
            )
        except (OSError, ValueError, json.JSONDecodeError) as error:
            parser.error(str(error))
        print(
            f"run_id={quality_result.run_id} dataset={quality_result.dataset_id} "
            f"state={quality_result.state.value} "
            f"records={quality_result.metrics.input_records} incidents={len(incidents_saved)}"
        )
        return 0
    if args.command == "incidents":
        try:
            database = _use_database(args.database)
            if args.incident_command == "init":
                upgrade_database(database)
                print(f"database initialized: {database.url.database}")
                return 0
            repository = SqlAlchemyIncidentRepository(database)
            if args.incident_command == "list":
                records = repository.list_incidents(
                    run_id=args.run_id,
                    dataset_id=args.dataset,
                    status=args.status,
                    severity=args.severity,
                    limit=args.limit,
                )
                for item in records:
                    print(
                        f"{item.incident_id[:12]} {item.run_id} {item.dataset_id} "
                        f"{item.rule} {item.severity} {item.status.value}"
                    )
                print(f"incidents: {len(records)}")
                return 0
            if args.incident_command == "annotate":
                annotation = annotate_incident(
                    repository,
                    args.incident_id,
                    IncidentAction(args.action),
                    actor=args.actor,
                    note=args.note,
                )
                print(f"annotation={annotation.annotation_id} action={annotation.action.value}")
                return 0
            if args.incident_command == "dashboard":
                return _run_dashboard(args.host, args.port, database.url.database or "")
        except (OSError, RuntimeError, ValueError) as error:
            parser.error(str(error))
    parser.print_help()
    return 0


def _evaluate_file(
    input_path: Path,
    policy_path: Path,
    evaluated_at: datetime,
    run_id: str | None,
) -> QualityResult:
    """Load observed JSONL and evaluate it without opening neighboring files."""
    records: list[dict[str, object]] = []
    with input_path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"linha {line_number} precisa ser objeto JSON")
            records.append(value)
    return evaluate_quality(
        records, load_policy(policy_path), evaluated_at=evaluated_at, run_id=run_id
    )


def _read_metrics(path: Path) -> dict[str, object]:
    """Read optional observed Gold metrics from a single local JSON object."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("gold-json precisa conter objeto JSON")
    return payload


def _use_database(path: Path | None) -> Any:
    """Select the one cached engine for this process and requested local path."""
    if path is not None:
        selected_path = str(path.expanduser().resolve())
        if get_database.cache_info().currsize:
            current = get_database()
            if current.url.database != selected_path:
                current.engine.dispose()
                get_database.cache_clear()
        os.environ["DATAOPS_AI_DB_PATH"] = selected_path
    return get_database()


def _repository(path: Path | None) -> SqlAlchemyIncidentRepository:
    """Build a repository only when the explicit Alembic schema exists."""
    database = _use_database(path)
    if not inspect(database.engine).has_table("alembic_version"):
        raise ValueError("banco não inicializado; execute `dataops-ai incidents init` primeiro")
    return SqlAlchemyIncidentRepository(database)


def _run_dashboard(host: str, port: int, database_path: str) -> int:
    """Run Streamlit bound to the explicit interface, loopback by default."""
    import ipaddress

    try:
        ipaddress.ip_address(host)
    except ValueError as error:
        raise ValueError("host precisa ser um endereço IP explícito") from error
    if not 1 <= port <= 65535:
        raise ValueError("port precisa ficar entre 1 e 65535")
    app = Path(__file__).resolve().parent / "dashboard" / "app.py"
    environment = os.environ.copy()
    environment["DATAOPS_AI_DB_PATH"] = database_path
    try:
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(app),
                "--server.address",
                host,
                "--server.port",
                str(port),
                "--server.headless",
                "true",
                "--browser.gatherUsageStats",
                "false",
            ],
            env=environment,
            check=False,
        ).returncode
    except KeyboardInterrupt:
        return 0


def _parse_datetime(value: str) -> datetime:
    """Converte argumento ISO-8601 com timezone para instante com offset.

    Args:
        value: Timestamp textual informado na CLI.

    Returns:
        Timestamp timezone-aware, posteriormente normalizado para UTC.

    Raises:
        argparse.ArgumentTypeError: Se formato ou timezone forem inválidos.
    """
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "use timestamp ISO-8601, por exemplo 2025-01-01T00:00:00Z"
        ) from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise argparse.ArgumentTypeError("o timestamp precisa informar timezone")
    return parsed
