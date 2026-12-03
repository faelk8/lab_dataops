"""Atalho de conveniência para gerar os dados de demonstração locais."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_SRC = Path(__file__).resolve().parents[1] / "src"
# Permite executar o script diretamente antes da instalação editável do pacote.
sys.path.insert(0, str(PROJECT_SRC))

from dataops_ai.cli import main  # noqa: E402


def run() -> int:
    """Encaminha argumentos ao subcomando oficial de geração.

    Returns:
        Código de saída do comando `dataops-ai generate`.
    """
    return main(["generate", *sys.argv[1:]])


if __name__ == "__main__":
    raise SystemExit(run())
