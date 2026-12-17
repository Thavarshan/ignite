"""Test double for MigrationEngine.

This module implements the MigrationEngine test double.
"""

from __future__ import annotations

from tests.unit.fakes.fake_connect import FakeConnect


class MigrationEngine:
    """Minimal async engine used by the online path."""

    def connect(self) -> FakeConnect:
        """Open a fake connection."""
        return FakeConnect()

    async def dispose(self) -> None:
        """Dispose of the fake engine."""
        return
