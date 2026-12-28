"""Versioned source content retained with provenance and deduplication.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.database import Base


class KnowledgeDocument(HasTimestamps, Base):
    """A versioned content snapshot associated with its source.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    __tablename__ = "knowledge_documents"
    __table_args__ = (
        Index(
            "uq_knowledge_documents_source_checksum",
            "source_id",
            "checksum",
            unique=True,
        ),
        Index("ix_knowledge_documents_source_version", "source_id", "version"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("knowledge_sources.id", ondelete="CASCADE"),
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255))
    content: Mapped[str | None] = mapped_column(Text, default=None)
    content_type: Mapped[str | None] = mapped_column(String(160), default=None)
    origin_uri: Mapped[str | None] = mapped_column(Text, default=None)
    version: Mapped[int] = mapped_column(Integer)
    checksum: Mapped[str] = mapped_column(String(64))
    metadata_json: Mapped[dict[str, str | int | float | bool | None]] = (
        mapped_column("metadata", JSON, default=dict)
    )
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )

    source = relationship("KnowledgeSource", back_populates="documents")
