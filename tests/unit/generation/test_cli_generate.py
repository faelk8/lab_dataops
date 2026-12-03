"""Testes de interface CLI de geração offline."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from _pytest.capture import CaptureFixture

from dataops_ai.cli import main


def test_generate_cli_writes_input_and_reference_in_separate_directories(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: CaptureFixture[str]
) -> None:
    """O subcomando cria eventos sem rótulo e manifesto em diretórios independentes."""
    monkeypatch.chdir(tmp_path)
    result = main(
        [
            "generate",
            "--seed",
            "11",
            "--records-per-dataset",
            "1",
        ]
    )

    assert result == 0
    run_dirs = list((tmp_path / "data" / "runs").iterdir())
    assert len(run_dirs) == 1
    input_path = run_dirs[0] / "input" / "events.jsonl"
    manifest_path = run_dirs[0] / "reference" / "manifest.jsonl"
    assert input_path.is_file()
    assert manifest_path.is_file()
    input_records = [json.loads(line) for line in input_path.read_text().splitlines()]
    manifest_records = [json.loads(line) for line in manifest_path.read_text().splitlines()]
    assert len(input_records) == len(manifest_records) == 3
    assert all("expected_incident_type" not in event for event in input_records)
    assert "run_id:" in capsys.readouterr().out


def test_generate_cli_rejects_zero_records_with_argument_error(capsys: CaptureFixture[str]) -> None:
    """Tamanho inválido informa o erro via CLI sem traceback de Python."""
    with pytest.raises(SystemExit) as error:
        main(["generate", "--records-per-dataset", "0"])

    assert error.value.code == 2
    assert "records_per_dataset deve ser maior que zero" in capsys.readouterr().err
