"""Test double for FakeContext.

This module implements the FakeContext test double.
"""

from __future__ import annotations

from typing import Any

from tests.unit.fakes.fake_config import FakeConfig
from tests.unit.fakes.fake_transaction import FakeTransaction


class FakeContext:
    """Minimal stand-in for the Alembic migration context."""

    def __init__(self, *, offline: bool, config_file_name: str | None) -> None:
        """Create a context in offline or online mode."""
        self.offline = offline
        self.config = FakeConfig(config_file_name)
        self.configured: list[dict[str, Any]] = []
        self.runs = 0

    def is_offline_mode(self) -> bool:
        """Report the configured mode."""
        return self.offline

    def configure(self, **kwargs: Any) -> None:
        """Record configuration calls."""
        self.configured.append(kwargs)

    def begin_transaction(self) -> FakeTransaction:
        """Return a transaction context manager."""
        return FakeTransaction()

    def run_migrations(self) -> None:
        """Record a migration run."""
        self.runs += 1
