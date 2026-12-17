"""Add the generated username to users.

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-17 00:08:00
"""

from __future__ import annotations

import re
import unicodedata
from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NON_ALPHANUMERIC = re.compile(r"[^a-z0-9]+")


def _username_for(name: str, taken: set[str]) -> str:
    """Derive a hyphenated username from ``name`` that is not in ``taken``.

    The rule mirrors the application's slug generation, so usernames created
    before and after this migration look the same.
    """
    ascii_text = (
        unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    )
    base = _NON_ALPHANUMERIC.sub("-", ascii_text.lower()).strip("-") or "user"
    candidate = base
    suffix = 2
    while candidate in taken:
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def upgrade() -> None:
    """Add ``users.username``, backfill existing users, and make it unique.

    Existing users are numbered in identifier order, so the first user with a
    given name keeps the plain username and later ones get a numeric suffix.
    """
    op.add_column(
        "users",
        sa.Column("username", sa.String(length=255), nullable=True),
    )
    connection = op.get_bind()
    rows = connection.execute(
        sa.text("SELECT id, name FROM users ORDER BY id"),
    ).all()
    taken: set[str] = set()
    for user_id, name in rows:
        username = _username_for(str(name), taken)
        taken.add(username)
        connection.execute(
            sa.text("UPDATE users SET username = :username WHERE id = :id"),
            {"username": username, "id": user_id},
        )
    op.alter_column("users", "username", nullable=False)
    op.create_index(
        op.f("ix_users_username"),
        "users",
        ["username"],
        unique=True,
    )


def downgrade() -> None:
    """Remove ``users.username`` and its index.

    Dropping the column also discards every generated username.
    """
    op.drop_index(op.f("ix_users_username"), table_name="users")
    op.drop_column("users", "username")
