"""Create the single-tenant knowledge base and source catalog.

Revision ID: 0029
Revises: 0028
Create Date: 2026-12-28 00:03:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0029"
down_revision: str | None = "0028"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_RESOURCES = [
    *("users", "roles", "permissions", "channels"),
    *("threads", "replies", "workflows", "tickets", "ticket_notes"),
    "knowledge_bases",
    "knowledge_sources",
]


def _timestamp_columns() -> list[sa.Column[object]]:
    """Build consistent creation and update timestamp columns."""
    return [
        sa.Column(
            name,
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        )
        for name in ("created_at", "updated_at")
    ]


def upgrade() -> None:
    """Create the application-level knowledge base and source records.

    The operation preserves source authorization and provenance rules.
    """
    op.alter_column(
        "permissions",
        "resource",
        existing_type=sa.String(length=32),
        type_=sa.Enum(
            *_RESOURCES,
            name="resources",
            native_enum=False,
            length=32,
        ),
        existing_nullable=False,
        postgresql_using="resource::text",
    )
    op.create_table(
        "knowledge_bases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text()),
        *_timestamp_columns(),
        sa.CheckConstraint("id = 1", name="ck_knowledge_bases_singleton_id"),
    )
    op.create_table(
        "knowledge_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "knowledge_base_id",
            sa.Integer(),
            sa.ForeignKey("knowledge_bases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("content_type", sa.String(length=160)),
        sa.Column("origin_uri", sa.Text()),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("checksum", sa.String(length=64)),
        sa.Column(
            "enabled",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=False,
        ),
        sa.Column("last_synced_at", sa.DateTime(timezone=True)),
        sa.Column("ingestion_error", sa.Text()),
        *_timestamp_columns(),
    )
    op.create_index(
        "ix_knowledge_sources_knowledge_base_id",
        "knowledge_sources",
        ["knowledge_base_id"],
    )
    op.create_index(
        "ix_knowledge_sources_status_enabled",
        "knowledge_sources",
        ["status", "enabled"],
    )
    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "source_id",
            sa.Integer(),
            sa.ForeignKey("knowledge_sources.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text()),
        sa.Column("content_type", sa.String(length=160)),
        sa.Column("origin_uri", sa.Text()),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("checksum", sa.String(length=64), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True)),
        *_timestamp_columns(),
    )
    op.create_index(
        "ix_knowledge_documents_source_id",
        "knowledge_documents",
        ["source_id"],
    )
    op.create_index(
        "uq_knowledge_documents_source_checksum",
        "knowledge_documents",
        ["source_id", "checksum"],
        unique=True,
    )
    op.create_index(
        "ix_knowledge_documents_source_version",
        "knowledge_documents",
        ["source_id", "version"],
    )
    op.execute(
        "INSERT INTO knowledge_bases (id, name, description) "
        "VALUES (1, 'Support knowledge', "
        "'Approved content used to ground support answers.')",
    )
    op.execute(
        "INSERT INTO permissions "
        "(name, resource, action, description, created_at, updated_at) "
        "SELECT 'knowledge_bases:' || action, 'knowledge_bases', action, "
        "'Manage application knowledge base metadata.', now(), now() "
        "FROM (VALUES ('read'), ('update')) AS actions(action)",
    )
    op.execute(
        "INSERT INTO permissions "
        "(name, resource, action, description, created_at, updated_at) "
        "SELECT 'knowledge_sources:' || action, 'knowledge_sources', action, "
        "'Manage approved knowledge sources.', now(), now() "
        "FROM (VALUES ('read'), ('create'), ('update'), ('delete')) "
        "AS actions(action)",
    )


def downgrade() -> None:
    """Remove knowledge records and the related permission catalog entries.

    The operation preserves source authorization and provenance rules.
    """
    op.execute(
        "DELETE FROM role_permission WHERE permission_id IN "
        "(SELECT id FROM permissions WHERE resource IN "
        "('knowledge_bases', 'knowledge_sources'))",
    )
    op.execute(
        "DELETE FROM permissions WHERE resource IN "
        "('knowledge_bases', 'knowledge_sources')",
    )
    op.drop_index(
        "ix_knowledge_documents_source_version",
        table_name="knowledge_documents",
    )
    op.drop_index(
        "uq_knowledge_documents_source_checksum",
        table_name="knowledge_documents",
    )
    op.drop_index(
        "ix_knowledge_documents_source_id",
        table_name="knowledge_documents",
    )
    op.drop_table("knowledge_documents")
    op.drop_index(
        "ix_knowledge_sources_status_enabled",
        table_name="knowledge_sources",
    )
    op.drop_index(
        "ix_knowledge_sources_knowledge_base_id",
        table_name="knowledge_sources",
    )
    op.drop_table("knowledge_sources")
    op.drop_table("knowledge_bases")
    op.alter_column(
        "permissions",
        "resource",
        existing_type=sa.String(length=32),
        type_=sa.Enum(
            *_RESOURCES[:-2],
            name="resources",
            native_enum=False,
            length=32,
        ),
        existing_nullable=False,
        postgresql_using="resource::text",
    )
