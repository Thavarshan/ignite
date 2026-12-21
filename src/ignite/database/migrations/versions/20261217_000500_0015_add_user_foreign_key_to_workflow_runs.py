"""Add the user foreign key to workflow runs.

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-17 00:05:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Link ``workflow_runs.user_id`` to ``users`` with cascading deletes.

    Runs whose user no longer exists are removed first, since they cannot
    satisfy the new foreign key.
    """
    workflow_runs = sa.table("workflow_runs", sa.column("user_id", sa.Integer))
    users = sa.table("users", sa.column("id", sa.Integer))
    op.execute(
        workflow_runs.delete().where(
            workflow_runs.c.user_id.not_in(sa.select(users.c.id)),
        ),
    )
    op.create_foreign_key(
        "fk_workflow_runs_user_id_users",
        "workflow_runs",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    """Remove the ``workflow_runs.user_id`` foreign key.

    The column and its index are kept, so the downgrade is data-preserving.
    """
    op.drop_constraint(
        "fk_workflow_runs_user_id_users",
        "workflow_runs",
        type_="foreignkey",
    )
