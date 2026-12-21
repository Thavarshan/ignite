"""Test double for FakeOp.

This module implements the FakeOp test double.
"""

from __future__ import annotations

from typing import Any


class FakeOp:
    """Record schema operations issued by the migration."""

    def __init__(self) -> None:
        """Start with no recorded operations."""
        self.calls: list[tuple[Any, ...]] = []

    def create_table(self, *args: Any, **kwargs: Any) -> None:
        """Record a table creation."""
        self.calls.append(("create_table", *args))

    def create_index(self, *args: Any, **kwargs: Any) -> None:
        """Record an index creation."""
        self.calls.append(("create_index", *args))

    def drop_index(self, *args: Any, **kwargs: Any) -> None:
        """Record an index drop."""
        self.calls.append(("drop_index", *args))

    def drop_table(self, *args: Any, **kwargs: Any) -> None:
        """Record a table drop."""
        self.calls.append(("drop_table", *args))

    def add_column(self, *args: Any, **kwargs: Any) -> None:
        """Record a column addition."""
        self.calls.append(("add_column", *args))

    def drop_column(self, *args: Any, **kwargs: Any) -> None:
        """Record a column drop."""
        self.calls.append(("drop_column", *args))
