"""Application-level knowledge base model.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from sqlalchemy import CheckConstraint, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.database import Base


class KnowledgeBase(HasTimestamps, Base):
    """The single application-level collection of approved support knowledge.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    __tablename__ = "knowledge_bases"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_knowledge_bases_singleton_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    sources = relationship(
        "KnowledgeSource",
        back_populates="knowledge_base",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
        order_by="KnowledgeSource.id",
    )
