"""Adaptadores de persistência local para incidentes."""

from dataops_ai.infrastructure.incidents.database import IncidentDatabase, get_database
from dataops_ai.infrastructure.incidents.repository import SqlAlchemyIncidentRepository

__all__ = ["IncidentDatabase", "SqlAlchemyIncidentRepository", "get_database"]
