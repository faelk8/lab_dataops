"""Contract checks for local pipeline source configuration."""

from __future__ import annotations

import pytest

from dataops_ai.infrastructure.pipelines.config import input_fixture_path


def test_input_fixture_path_uses_repository_default_when_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The default source is stable when no path override is supplied."""
    monkeypatch.delenv("DATAOPS_AI_INPUT_PATH", raising=False)

    assert input_fixture_path("data/input.jsonl") == "data/input.jsonl"


def test_input_fixture_path_accepts_local_override(monkeypatch: pytest.MonkeyPatch) -> None:
    """An explicit local fixture path overrides the repository default."""
    monkeypatch.setenv("DATAOPS_AI_INPUT_PATH", "/tmp/fixture/input/events.jsonl")

    assert input_fixture_path("data/input.jsonl") == "/tmp/fixture/input/events.jsonl"
