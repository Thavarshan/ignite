"""Test double for BootstrapContainer.

This module implements the BootstrapContainer test double.
"""

from ignite.app.contracts.database_health import DatabaseHealth
from ignite.app.repositories.database_health import SqlDatabaseHealth
from tests.unit.fakes.bootstrap_engine import BootstrapEngine


class BootstrapContainer:
    """Container stub returning the database health check for one engine."""

    def __init__(self, engine: BootstrapEngine) -> None:
        """Store the engine the health check runs on."""
        self.engine = engine

    async def get(self, dependency: object) -> DatabaseHealth:
        """Return a health check bound to the stored engine."""
        assert dependency is DatabaseHealth
        return SqlDatabaseHealth(self.engine)  # type: ignore[arg-type]
