"""Create durable user activity timeline.

Revision ID: 0024
Revises: 0023
Create Date: 2026-12-22 00:01:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0024"
down_revision: str | None = "0023"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the durable activity table and lookup indexes.

    The event identifier is unique so redelivered outbox events cannot create
    duplicate timeline entries.
    """
    op.create_table(
        "user_activity",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "actor_user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_user_activity_event_id",
        "user_activity",
        ["event_id"],
        unique=True,
    )
    op.create_index(
        "ix_user_activity_user_occurred",
        "user_activity",
        ["user_id", "occurred_at"],
    )


def downgrade() -> None:
    """Drop the activity table.

    Removes the supporting indexes before dropping the table.
    """
    op.drop_index("ix_user_activity_user_occurred", table_name="user_activity")
    op.drop_index("ix_user_activity_event_id", table_name="user_activity")
    op.drop_table("user_activity")
