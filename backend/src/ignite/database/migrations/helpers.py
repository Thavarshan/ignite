"""Shared Alembic migration helpers.

This module implements shared Alembic migration helpers.
"""

from __future__ import annotations

from typing import Any

import sqlalchemy as sa

__all__ = ["timestamp_columns"]


def timestamp_columns() -> tuple[sa.Column[Any], sa.Column[Any]]:
    """Return the shared created-at and updated-at columns.

    Returns:
        The ``created_at`` and ``updated_at`` columns.
    """
    return (
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
