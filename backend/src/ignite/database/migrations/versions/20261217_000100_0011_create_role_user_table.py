"""Create the role_user table.

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-17 00:01:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the ``role_user`` pivot table.

    The ``role_user`` pivot table is created.
    """
    op.create_table(
        "role_user",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["roles.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "role_id"),
    )
    op.create_index("ix_role_user_role_id", "role_user", ["role_id"])


def downgrade() -> None:
    """Drop the ``role_user`` pivot table.

    The ``role_user`` pivot table is dropped.
    """
    op.drop_index("ix_role_user_role_id", table_name="role_user")
    op.drop_table("role_user")
