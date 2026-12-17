"""Create the permissions table.

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-17 00:02:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

from ignite.database.migrations.helpers import timestamp_columns

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the ``permissions`` table.

    The ``permissions`` table is created.
    """
    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column(
            "resource",
            sa.Enum(
                "users",
                "roles",
                "permissions",
                "channels",
                "threads",
                "replies",
                name="resources",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("action", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        *timestamp_columns(),
    )
    op.create_index(
        "ix_permissions_name",
        "permissions",
        ["name"],
        unique=True,
    )
    op.create_index("ix_permissions_resource", "permissions", ["resource"])


def downgrade() -> None:
    """Drop the ``permissions`` table.

    The ``permissions`` table is dropped.
    """
    op.drop_index("ix_permissions_resource", table_name="permissions")
    op.drop_index("ix_permissions_name", table_name="permissions")
    op.drop_table("permissions")
