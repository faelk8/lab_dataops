"""Validação de limites fornecidos por operadores na política JSON."""

import json
from pathlib import Path

import pytest

from dataops_ai.application.quality.policy_config import load_policy


def test_invalid_decimal_range_reports_configuration_error(tmp_path: Path) -> None:
    """Um limite textual inválido gera erro de configuração tratável pela CLI."""
    path = tmp_path / "policy.json"
    path.write_text(
        json.dumps(
            {
                "dataset_id": "orders",
                "rules": [
                    {
                        "name": "range:quantity",
                        "threshold": {"minimum": "inválido", "maximum": 10},
                        "severity": "error",
                        "action": "investigar",
                        "owner": "qualidade",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="limites numéricos"):
        load_policy(path)
