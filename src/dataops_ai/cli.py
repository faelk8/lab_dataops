"""Interface de linha de comando do laboratório."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from dataops_ai import __version__
from dataops_ai.domain.contracts import DatasetName
from dataops_ai.infrastructure.generation import Scenario, generate_dataset, write_generation


def _parser() -> argparse.ArgumentParser:
    """Cria o parser da CLI.

    Returns:
        Parser configurado com os comandos disponíveis.
    """
    parser = argparse.ArgumentParser(prog="dataops-ai")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("healthcheck", help="Confirma que o processo pode responder localmente.")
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
    parser.print_help()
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
