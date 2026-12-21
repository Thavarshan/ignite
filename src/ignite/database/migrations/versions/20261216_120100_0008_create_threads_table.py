"""Create the threads table.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-16 12:01:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

from ignite.database.migrations.helpers import timestamp_columns

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the ``threads`` table.

    The ``threads`` table is created.
    """
    op.create_table(
        "threads",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("channel_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=255), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["channel_id"],
            ["channels.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_threads_slug", "threads", ["slug"], unique=True)
    op.create_index("ix_threads_channel_id", "threads", ["channel_id"])
    op.create_index("ix_threads_user_id", "threads", ["user_id"])


def downgrade() -> None:
    """Drop the ``threads`` table.

    The ``threads`` table is dropped.
    """
    op.drop_index("ix_threads_user_id", table_name="threads")
    op.drop_index("ix_threads_channel_id", table_name="threads")
    op.drop_index("ix_threads_slug", table_name="threads")
    op.drop_table("threads")
