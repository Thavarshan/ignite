"""Test double for FakeConnect.

This module implements the FakeConnect test double.
"""

from __future__ import annotations

from tests.unit.fakes.migration_connection import MigrationConnection


class FakeConnect:
    """Async context manager for a fake connection."""

    async def __aenter__(self) -> MigrationConnection:
        """Open the connection."""
        return MigrationConnection()

    async def __aexit__(self, *args: object) -> None:
        """Close the connection."""
        return
