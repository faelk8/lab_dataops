"""Explicit Alembic upgrade entry point for the incident store."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config

from dataops_ai.infrastructure.incidents.database import IncidentDatabase


def upgrade_database(database: IncidentDatabase, revision: str = "head") -> None:
    """Upgrade the configured local database through checked-in migrations.

    Args:
        database: Shared application database engine.
        revision: Alembic target revision, defaulting to the latest version.
    """
    project_root = Path(__file__).resolve().parents[4]
    config = Config(str(project_root / "alembic.ini"))
    config.set_main_option("script_location", str(project_root / "migrations"))
    with database.engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, revision)
