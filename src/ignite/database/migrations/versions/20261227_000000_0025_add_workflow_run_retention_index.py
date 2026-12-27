"""Index workflow records for retention pruning.

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-27 00:00:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0025"
down_revision: str | None = "0024"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Index the timestamp used to prune expired AI workflow records.

    The index keeps retention cleanup bounded as the table grows.
    """
    op.create_index(
        "ix_workflow_runs_created_at",
        "workflow_runs",
        ["created_at"],
    )


def downgrade() -> None:
    """Remove the workflow retention index.

    No workflow records are modified.
    """
    op.drop_index(
        "ix_workflow_runs_created_at",
        table_name="workflow_runs",
    )
