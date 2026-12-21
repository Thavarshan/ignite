"""Add the idempotency key to workflow runs.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-17 00:06:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add ``workflow_runs.idempotency_key`` and make it unique per user.

    Existing runs have no key. Nulls never conflict, so they remain valid.
    """
    op.add_column(
        "workflow_runs",
        sa.Column("idempotency_key", sa.String(length=255), nullable=True),
    )
    op.create_unique_constraint(
        "uq_workflow_runs_user_id_idempotency_key",
        "workflow_runs",
        ["user_id", "idempotency_key"],
    )


def downgrade() -> None:
    """Remove the unique constraint and the idempotency key column.

    Keys stored on runs are discarded, so retries after a downgrade create
    new runs.
    """
    op.drop_constraint(
        "uq_workflow_runs_user_id_idempotency_key",
        "workflow_runs",
        type_="unique",
    )
    op.drop_column("workflow_runs", "idempotency_key")
