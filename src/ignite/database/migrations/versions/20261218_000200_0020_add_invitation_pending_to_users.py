"""Add the invitation pending flag to users.

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-18 00:02:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add ``invitation_pending`` to ``users``.

    Users who already hold an outstanding setup token are marked as pending,
    so their invitations keep working.
    """
    op.add_column(
        "users",
        sa.Column(
            "invitation_pending",
            sa.Boolean(),
            server_default="false",
            nullable=False,
        ),
    )
    op.execute(
        "UPDATE users SET invitation_pending = true "
        "WHERE setup_token_hash IS NOT NULL",
    )


def downgrade() -> None:
    """Remove the ``invitation_pending`` column from ``users``.

    Pending invitations stop being tracked once the column is gone.
    """
    op.drop_column("users", "invitation_pending")
