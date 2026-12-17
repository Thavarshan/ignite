"""Test double for MigrationConnection.

This module implements the MigrationConnection test double.
"""

from __future__ import annotations

from typing import Any


class MigrationConnection:
    """Minimal async connection used by the online path."""

    async def run_sync(self, function: Any) -> None:
        """Run a synchronous migration function."""
        function(self)
