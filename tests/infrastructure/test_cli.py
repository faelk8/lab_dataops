"""Verificações do ponto de entrada inicial do pacote."""

from __future__ import annotations

from dataops_ai import __version__
from dataops_ai.cli import main


def test_version_is_available() -> None:
    """A versão do pacote é uma string não vazia."""
    assert __version__


def test_healthcheck_command_exits_successfully() -> None:
    """O comando de healthcheck pode ser chamado sem rede ou serviços externos."""
    assert main(["healthcheck"]) == 0
