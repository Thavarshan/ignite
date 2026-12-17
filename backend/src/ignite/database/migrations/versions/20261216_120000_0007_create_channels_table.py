"""Create the channels table.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-16 12:00:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

from ignite.database.migrations.helpers import timestamp_columns

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the ``channels`` table.

    The ``channels`` table is created.
    """
    op.create_table(
        "channels",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_channels_slug", "channels", ["slug"], unique=True)
    op.create_index("ix_channels_user_id", "channels", ["user_id"])


def downgrade() -> None:
    """Drop the ``channels`` table.

    The ``channels`` table is dropped.
    """
    op.drop_index("ix_channels_user_id", table_name="channels")
    op.drop_index("ix_channels_slug", table_name="channels")
    op.drop_table("channels")
