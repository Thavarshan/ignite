"""Create the role_permission table.

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-17 00:03:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the ``role_permission`` pivot table.

    The ``role_permission`` pivot table is created.
    """
    op.create_table(
        "role_permission",
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("permission_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["roles.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["permission_id"],
            ["permissions.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("role_id", "permission_id"),
    )
    op.create_index(
        "ix_role_permission_permission_id",
        "role_permission",
        ["permission_id"],
    )


def downgrade() -> None:
    """Drop the ``role_permission`` pivot table.

    The ``role_permission`` pivot table is dropped.
    """
    op.drop_index(
        "ix_role_permission_permission_id",
        table_name="role_permission",
    )
    op.drop_table("role_permission")
