"""Add support context and execution metadata to workflow runs.

Revision ID: 0028
Revises: 0027
Create Date: 2026-12-28 00:02:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0028"
down_revision: str | None = "0027"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Expand workflow records with context, structured data and tracing.

    This migration preserves existing runs with general-prompt defaults.
    """
    op.drop_constraint(
        "uq_workflow_runs_user_id_idempotency_key",
        "workflow_runs",
        type_="unique",
    )
    op.add_column(
        "workflow_runs",
        sa.Column(
            "idempotency_scope",
            sa.String(length=255),
            server_default="prompt",
            nullable=False,
        ),
    )
    op.create_unique_constraint(
        "uq_workflow_runs_user_scope_idempotency_key",
        "workflow_runs",
        ["user_id", "idempotency_scope", "idempotency_key"],
    )
    op.add_column(
        "workflow_runs",
        sa.Column(
            "purpose",
            sa.String(length=64),
            server_default="prompt",
            nullable=False,
        ),
    )
    op.add_column(
        "workflow_runs",
        sa.Column(
            "prompt_version",
            sa.String(length=64),
            server_default="1",
            nullable=False,
        ),
    )
    op.add_column(
        "workflow_runs",
        sa.Column(
            "input_data",
            sa.JSON(),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
    )
    op.alter_column("workflow_runs", "input_data", server_default=None)
    op.add_column("workflow_runs", sa.Column("output_data", sa.JSON()))
    op.add_column(
        "workflow_runs",
        sa.Column("provider", sa.String(length=100)),
    )
    op.add_column(
        "workflow_runs",
        sa.Column("ticket_id", sa.Integer()),
    )
    op.create_foreign_key(
        "fk_workflow_runs_ticket_id_tickets",
        "workflow_runs",
        "tickets",
        ["ticket_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_workflow_runs_ticket_id",
        "workflow_runs",
        ["ticket_id"],
    )
    op.add_column(
        "workflow_runs",
        sa.Column("conversation_id", sa.Integer()),
    )
    op.create_foreign_key(
        "fk_workflow_runs_conversation_id_ticket_conversations",
        "workflow_runs",
        "ticket_conversations",
        ["conversation_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_workflow_runs_conversation_id",
        "workflow_runs",
        ["conversation_id"],
    )
    op.add_column(
        "workflow_runs",
        sa.Column("correlation_id", sa.Uuid()),
    )
    op.create_unique_constraint(
        "uq_workflow_runs_correlation_id",
        "workflow_runs",
        ["correlation_id"],
    )
    op.add_column("workflow_runs", sa.Column("job_id", sa.Uuid()))
    op.add_column("workflow_runs", sa.Column("execution_id", sa.Uuid()))
    op.add_column(
        "workflow_runs",
        sa.Column("started_at", sa.DateTime(timezone=True)),
    )
    op.add_column(
        "workflow_runs",
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.add_column("workflow_runs", sa.Column("duration_ms", sa.Integer()))
    op.add_column(
        "workflow_runs",
        sa.Column(
            "attempt_count",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
    )
    op.add_column(
        "workflow_runs",
        sa.Column("cancelled_at", sa.DateTime(timezone=True)),
    )
    op.add_column(
        "workflow_runs",
        sa.Column("error_code", sa.String(length=100)),
    )


def downgrade() -> None:
    """Remove support context and execution metadata.

    Structured context and execution identifiers are discarded.
    """
    op.drop_column("workflow_runs", "error_code")
    op.drop_column("workflow_runs", "cancelled_at")
    op.drop_column("workflow_runs", "attempt_count")
    op.drop_column("workflow_runs", "duration_ms")
    op.drop_column("workflow_runs", "finished_at")
    op.drop_column("workflow_runs", "started_at")
    op.drop_column("workflow_runs", "execution_id")
    op.drop_column("workflow_runs", "job_id")
    op.drop_constraint(
        "uq_workflow_runs_correlation_id",
        "workflow_runs",
        type_="unique",
    )
    op.drop_column("workflow_runs", "correlation_id")
    op.drop_index(
        "ix_workflow_runs_conversation_id",
        table_name="workflow_runs",
    )
    op.drop_constraint(
        "fk_workflow_runs_conversation_id_ticket_conversations",
        "workflow_runs",
        type_="foreignkey",
    )
    op.drop_column("workflow_runs", "conversation_id")
    op.drop_index("ix_workflow_runs_ticket_id", table_name="workflow_runs")
    op.drop_constraint(
        "fk_workflow_runs_ticket_id_tickets",
        "workflow_runs",
        type_="foreignkey",
    )
    op.drop_column("workflow_runs", "ticket_id")
    op.drop_column("workflow_runs", "provider")
    op.drop_column("workflow_runs", "output_data")
    op.drop_column("workflow_runs", "input_data")
    op.drop_column("workflow_runs", "prompt_version")
    op.drop_column("workflow_runs", "purpose")
    op.drop_constraint(
        "uq_workflow_runs_user_scope_idempotency_key",
        "workflow_runs",
        type_="unique",
    )
    op.drop_column("workflow_runs", "idempotency_scope")
    op.create_unique_constraint(
        "uq_workflow_runs_user_id_idempotency_key",
        "workflow_runs",
        ["user_id", "idempotency_key"],
    )
