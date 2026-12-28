"""Create the support ticket domain.

Revision ID: 0026
Revises: 0025
Create Date: 2026-12-28 00:00:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

from ignite.database.migrations.helpers import timestamp_columns

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0026"
down_revision: str | None = "0025"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create tickets, private conversations, messages, and status history.

    The migration keeps the database schema aligned with the ticket models.
    """
    op.create_table(
        "tickets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("requester_id", sa.Integer(), nullable=False),
        sa.Column("assigned_to_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("team", sa.String(length=100), nullable=True),
        sa.Column(
            "source",
            sa.String(length=32),
            server_default="portal",
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="open",
            nullable=False,
        ),
        sa.Column(
            "priority",
            sa.String(length=32),
            server_default="normal",
            nullable=False,
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["requester_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["assigned_to_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
    )
    op.create_index("ix_tickets_requester_id", "tickets", ["requester_id"])
    op.create_index("ix_tickets_assigned_to_id", "tickets", ["assigned_to_id"])
    op.create_index(
        "ix_tickets_status_created_at",
        "tickets",
        ["status", "created_at"],
    )
    op.create_index(
        "ix_tickets_assigned_to_status",
        "tickets",
        ["assigned_to_id", "status"],
    )

    op.create_table(
        "ticket_conversations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticket_id", sa.Integer(), nullable=False),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["ticket_id"],
            ["tickets.id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        "ix_ticket_conversations_ticket_id",
        "ticket_conversations",
        ["ticket_id"],
        unique=True,
    )

    op.create_table(
        "ticket_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column(
            "is_internal",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["ticket_conversations.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["author_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
    )
    op.create_index(
        "ix_ticket_messages_conversation_id",
        "ticket_messages",
        ["conversation_id"],
    )
    op.create_index(
        "ix_ticket_messages_author_id",
        "ticket_messages",
        ["author_id"],
    )

    op.create_table(
        "ticket_status_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticket_id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("from_status", sa.String(length=32), nullable=True),
        sa.Column("to_status", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["ticket_id"],
            ["tickets.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
    )
    op.create_index(
        "ix_ticket_status_history_ticket_id",
        "ticket_status_history",
        ["ticket_id"],
    )
    op.create_index(
        "ix_ticket_status_history_actor_id",
        "ticket_status_history",
        ["actor_id"],
    )


def downgrade() -> None:
    """Drop ticket history and conversation records before tickets.

    The migration keeps the database schema aligned with the ticket models.
    """
    op.drop_index(
        "ix_ticket_status_history_actor_id",
        table_name="ticket_status_history",
    )
    op.drop_index(
        "ix_ticket_status_history_ticket_id",
        table_name="ticket_status_history",
    )
    op.drop_table("ticket_status_history")
    op.drop_index("ix_ticket_messages_author_id", table_name="ticket_messages")
    op.drop_index(
        "ix_ticket_messages_conversation_id",
        table_name="ticket_messages",
    )
    op.drop_table("ticket_messages")
    op.drop_index(
        "ix_ticket_conversations_ticket_id",
        table_name="ticket_conversations",
    )
    op.drop_table("ticket_conversations")
    op.drop_index("ix_tickets_assigned_to_status", table_name="tickets")
    op.drop_index("ix_tickets_status_created_at", table_name="tickets")
    op.drop_index("ix_tickets_assigned_to_id", table_name="tickets")
    op.drop_index("ix_tickets_requester_id", table_name="tickets")
    op.drop_table("tickets")
