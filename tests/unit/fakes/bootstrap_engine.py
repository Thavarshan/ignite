"""Test double for BootstrapEngine.

This module implements the BootstrapEngine test double.
"""

from __future__ import annotations

from tests.unit.fakes.bootstrap_connection import BootstrapConnection


class BootstrapEngine:
    """Engine stub that connects or fails on demand."""

    def __init__(self, fail: bool = False) -> None:
        """Store whether connecting should fail."""
        self.fail = fail

    def connect(self) -> BootstrapConnection:
        """Return a fake connection or raise when unavailable."""
        if self.fail:
            raise OSError("down")
        return BootstrapConnection()
