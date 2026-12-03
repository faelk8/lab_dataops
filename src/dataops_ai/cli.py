"""Interface de linha de comando do laboratório."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from dataops_ai import __version__


def _parser() -> argparse.ArgumentParser:
    """Cria o parser da CLI.

    Returns:
        Parser configurado com os comandos disponíveis.
    """
    parser = argparse.ArgumentParser(prog="dataops-ai")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("healthcheck", help="Confirma que o processo pode responder localmente.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Executa a CLI do laboratório.

    Args:
        argv: Argumentos explícitos, ou `None` para usar os argumentos do processo.

    Returns:
        Código de saída compatível com o shell.
    """
    args = _parser().parse_args(argv)
    if args.command == "healthcheck":
        return 0
    _parser().print_help()
    return 0
