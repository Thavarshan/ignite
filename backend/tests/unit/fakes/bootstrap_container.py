"""Test double for BootstrapContainer.

This module implements the BootstrapContainer test double.
"""

from tests.unit.fakes.bootstrap_engine import BootstrapEngine


class BootstrapContainer:
    """Container stub returning a single engine."""

    def __init__(self, engine: BootstrapEngine) -> None:
        """Store the engine to return."""
        self.engine = engine

    async def get(self, dependency: object) -> BootstrapEngine:
        """Return the stored engine."""
        return self.engine
