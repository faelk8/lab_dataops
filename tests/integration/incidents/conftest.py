"""Fixtures for isolated, migration-backed incident-store integration tests."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from dataops_ai.infrastructure.incidents import SqlAlchemyIncidentRepository, get_database
from dataops_ai.infrastructure.incidents.migrations import upgrade_database


@pytest.fixture
def incident_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[SqlAlchemyIncidentRepository]:
    """Give each test a fresh SQLite file and explicit Alembic migration."""
    database_file = tmp_path / "incidents.sqlite3"
    monkeypatch.setenv("DATAOPS_AI_DB_PATH", str(database_file))
    get_database.cache_clear()
    database = get_database()
    upgrade_database(database)
    yield SqlAlchemyIncidentRepository(database)
    database.engine.dispose()
    get_database.cache_clear()
