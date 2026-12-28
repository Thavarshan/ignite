"""Registered knowledge source and its current processing state.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 — SQLAlchemy resolves mapped types.
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.app.enums.knowledge_source_status import KnowledgeSourceStatus
from ignite.app.enums.knowledge_source_type import KnowledgeSourceType
from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.knowledge_base import KnowledgeBase
    from ignite.app.models.knowledge_document import KnowledgeDocument


class KnowledgeSource(HasTimestamps, Base):
    """A registered origin whose content may be ingested and retrieved.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    __tablename__ = "knowledge_sources"
    __table_args__ = (
        Index("ix_knowledge_sources_status_enabled", "status", "enabled"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    knowledge_base_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("knowledge_bases.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255))
    source_type: Mapped[str] = mapped_column(
        String(32),
        default=KnowledgeSourceType.MANUAL.value,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        default=KnowledgeSourceStatus.PENDING.value,
    )
    content_type: Mapped[str | None] = mapped_column(String(160), default=None)
    origin_uri: Mapped[str | None] = mapped_column(Text, default=None)
    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        server_default="1",
    )
    checksum: Mapped[str | None] = mapped_column(String(64), default=None)
    enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )
    ingestion_error: Mapped[str | None] = mapped_column(Text, default=None)

    knowledge_base: Mapped[KnowledgeBase] = relationship(
        back_populates="sources",
        lazy="selectin",
    )
    documents: Mapped[list[KnowledgeDocument]] = relationship(
        back_populates="source",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
        order_by="KnowledgeDocument.version.desc()",
    )

    @property
    def document_count(self) -> int:
        """Return the number of retained content snapshots.

        The operation preserves source authorization and provenance rules.
        """
        cached = getattr(self, "_document_count", None)
        if isinstance(cached, int):
            return cached
        return len(self.documents)

    @document_count.setter
    def document_count(self, count: int) -> None:
        """Cache a count selected separately from document content.

        The operation preserves source authorization and provenance rules.
        """
        setattr(  # noqa: B010 — cache is a transient SQLAlchemy attribute.
            self,
            "_document_count",
            count,
        )
