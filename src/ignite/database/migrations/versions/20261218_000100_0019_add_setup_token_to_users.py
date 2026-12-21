"""Add the password setup token to users.

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-18 00:01:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the hashed setup token and its expiry to ``users``.

    The token is stored as a SHA-256 hash, so a database read cannot be used
    to set a password.
    """
    op.add_column(
        "users",
        sa.Column("setup_token_hash", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column(
            "setup_token_expires_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.create_index(
        op.f("ix_users_setup_token_hash"),
        "users",
        ["setup_token_hash"],
        unique=True,
    )


def downgrade() -> None:
    """Remove the setup token columns and their index.

    Pending invitations stop working once the columns are gone.
    """
    op.drop_index(op.f("ix_users_setup_token_hash"), table_name="users")
    op.drop_column("users", "setup_token_expires_at")
    op.drop_column("users", "setup_token_hash")
