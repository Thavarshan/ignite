"""Create the roles table.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-17 00:00:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

from ignite.database.migrations.helpers import timestamp_columns

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the ``roles`` table.

    The ``roles`` table is created.
    """
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        *timestamp_columns(),
    )
    op.create_index("ix_roles_slug", "roles", ["slug"], unique=True)


def downgrade() -> None:
    """Drop the ``roles`` table.

    The ``roles`` table is dropped.
    """
    op.drop_index("ix_roles_slug", table_name="roles")
    op.drop_table("roles")
