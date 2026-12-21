"""Add assigned_to_id to threads table.

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-17 00:04:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the ``assigned_to_id`` column to ``threads``.

    The ``assigned_to_id`` column to ``threads`` is added.
    """
    op.add_column(
        "threads",
        sa.Column("assigned_to_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_threads_assigned_to_id_users",
        "threads",
        "users",
        ["assigned_to_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_threads_assigned_to_id",
        "threads",
        ["assigned_to_id"],
    )


def downgrade() -> None:
    """Drop the ``assigned_to_id`` column from ``threads``.

    The ``assigned_to_id`` column from ``threads`` is dropped.
    """
    op.drop_index("ix_threads_assigned_to_id", table_name="threads")
    op.drop_constraint(
        "fk_threads_assigned_to_id_users",
        "threads",
        type_="foreignkey",
    )
    op.drop_column("threads", "assigned_to_id")
