"""Test double for BootstrapConnection.

This module implements the BootstrapConnection test double.
"""

from __future__ import annotations


class BootstrapConnection:
    """Connection stub that accepts any statement."""

    async def __aenter__(self) -> BootstrapConnection:
        """Enter the connection context."""
        return self

    async def __aexit__(self, *args: object) -> None:
        """Leave the connection context."""
        return

    async def execute(self, statement: object) -> None:
        """Accept the statement without running it."""
        return
