"""Create the replies table.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-16 12:02:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

from ignite.database.migrations.helpers import timestamp_columns

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the ``replies`` table.

    The ``replies`` table is created.
    """
    op.create_table(
        "replies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("thread_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["thread_id"],
            ["threads.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_replies_thread_id", "replies", ["thread_id"])
    op.create_index("ix_replies_user_id", "replies", ["user_id"])


def downgrade() -> None:
    """Drop the ``replies`` table.

    The ``replies`` table is dropped.
    """
    op.drop_index("ix_replies_user_id", table_name="replies")
    op.drop_index("ix_replies_thread_id", table_name="replies")
    op.drop_table("replies")
