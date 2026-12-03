"""Engine SQLAlchemy e sessões curtas para o banco local de incidentes."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import QueuePool


@dataclass(slots=True)
class IncidentDatabase:
    """Infraestrutura de banco compartilhada com sessões independentes."""

    engine: Engine
    session_factory: sessionmaker[Session]
    url: URL

    @contextmanager
    def session(self) -> Iterator[Session]:
        """Abre, confirma ou reverte uma transação e sempre fecha a sessão."""
        session = self.session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()


@lru_cache(maxsize=1)
def get_database() -> IncidentDatabase:
    """Cria uma única engine SQLite por processo com pool limitado."""
    configured = Path(os.environ.get("DATAOPS_AI_DB_PATH", "data/incidents.sqlite3"))
    path = configured.expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    url = URL.create("sqlite+pysqlite", database=str(path))
    engine = create_engine(
        url,
        poolclass=QueuePool,
        pool_size=2,
        max_overflow=0,
        pool_timeout=5,
        pool_recycle=1800,
        pool_pre_ping=True,
        connect_args={"check_same_thread": False, "timeout": 5},
    )

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(connection: object, _record: object) -> None:
        """Enable SQLite referential integrity for each pooled connection."""
        cursor = connection.cursor()  # type: ignore[attr-defined]
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()

    return IncidentDatabase(engine, sessionmaker(bind=engine, expire_on_commit=False), url)
