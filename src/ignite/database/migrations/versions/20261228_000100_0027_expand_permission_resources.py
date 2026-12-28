"""Expand permission resource names for support tickets.

Revision ID: 0027
Revises: 0026
Create Date: 2026-12-28 00:01:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0027"
down_revision: str | None = "0026"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_RESOURCES = (
    "users",
    "roles",
    "permissions",
    "channels",
    "threads",
    "replies",
    "workflows",
    "tickets",
    "ticket_notes",
)


def upgrade() -> None:
    """Allow the longer ticket-note resource identifier.

    The migration keeps the database schema aligned with the ticket models.
    """
    op.alter_column(
        "permissions",
        "resource",
        existing_type=sa.String(length=11),
        type_=sa.Enum(
            *_RESOURCES,
            name="resources",
            native_enum=False,
            length=32,
        ),
        existing_nullable=False,
    )


def downgrade() -> None:
    """Remove ticket-note grants before restoring the previous column size.

    The migration keeps the database schema aligned with the ticket models.
    """
    op.execute(
        sa.text("DELETE FROM permissions WHERE resource = 'ticket_notes'"),
    )
    op.alter_column(
        "permissions",
        "resource",
        existing_type=sa.String(length=32),
        type_=sa.Enum(
            *_RESOURCES[:-1],
            name="resources",
            native_enum=False,
            length=11,
        ),
        existing_nullable=False,
    )
