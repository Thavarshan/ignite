"""Add token usage to workflow runs.

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-18 00:03:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the token columns and an index for per-user usage totals.

    Runs that finished before this migration keep empty token counts, so they
    do not count toward a user's token allowance.
    """
    op.add_column(
        "workflow_runs",
        sa.Column("input_tokens", sa.Integer(), nullable=True),
    )
    op.add_column(
        "workflow_runs",
        sa.Column("output_tokens", sa.Integer(), nullable=True),
    )
    op.create_index(
        "ix_workflow_runs_user_id_created_at",
        "workflow_runs",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    """Remove the token columns and their index.

    Recorded token usage is lost.
    """
    op.drop_index(
        "ix_workflow_runs_user_id_created_at",
        table_name="workflow_runs",
    )
    op.drop_column("workflow_runs", "output_tokens")
    op.drop_column("workflow_runs", "input_tokens")
