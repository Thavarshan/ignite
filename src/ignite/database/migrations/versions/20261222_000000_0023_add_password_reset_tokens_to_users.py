"""Add password reset token fields to users.

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-22 00:00:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0023"
down_revision: str | None = "0022"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add separate hashed-token and expiry columns for password resets.

    The reset token hash has a unique index for constant-time account lookup.
    """
    op.add_column(
        "users",
        sa.Column(
            "password_reset_token_hash",
            sa.String(length=64),
            nullable=True,
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "password_reset_expires_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.create_index(
        op.f("ix_users_password_reset_token_hash"),
        "users",
        ["password_reset_token_hash"],
        unique=True,
    )


def downgrade() -> None:
    """Remove password reset token fields.

    Drop the index before removing the associated columns.
    """
    op.drop_index(
        op.f("ix_users_password_reset_token_hash"),
        table_name="users",
    )
    op.drop_column("users", "password_reset_expires_at")
    op.drop_column("users", "password_reset_token_hash")
