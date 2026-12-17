"""Add the retry settings to failed jobs.

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-17 00:07:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Store what a retry needs: the attempt limit, timeout and backoff.

    Failed jobs recorded before this migration default to a single attempt,
    no timeout and no backoff, which is how they were run.
    """
    op.add_column(
        "failed_jobs",
        sa.Column(
            "max_attempts",
            sa.Integer(),
            nullable=False,
            server_default="1",
        ),
    )
    op.add_column(
        "failed_jobs",
        sa.Column("timeout", sa.Float(), nullable=True),
    )
    op.add_column(
        "failed_jobs",
        sa.Column("backoff", sa.JSON(), nullable=True),
    )
    op.execute("UPDATE failed_jobs SET backoff = '[]' WHERE backoff IS NULL")
    op.alter_column("failed_jobs", "backoff", nullable=False)


def downgrade() -> None:
    """Remove the retry settings from failed jobs.

    Requeue information is lost, so failed jobs can no longer be retried
    faithfully after a downgrade.
    """
    op.drop_column("failed_jobs", "backoff")
    op.drop_column("failed_jobs", "timeout")
    op.drop_column("failed_jobs", "max_attempts")
