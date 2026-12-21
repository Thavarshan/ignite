"""Test double for FakeTransaction.

This module implements the FakeTransaction test double.
"""

from __future__ import annotations


class FakeTransaction:
    """Context manager returned by the fake Alembic context."""

    def __enter__(self) -> FakeTransaction:
        """Enter the transaction."""
        return self

    def __exit__(self, *args: object) -> None:
        """Exit the transaction."""
        return
