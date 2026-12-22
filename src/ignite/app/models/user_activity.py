"""Durable activity timeline model.

Stores immutable, user-scoped activity records derived from domain events.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 — SQLAlchemy resolves mapped types.
from typing import TYPE_CHECKING, Any
from uuid import UUID  # noqa: TC003 — SQLAlchemy resolves mapped types.

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.user import User


class UserActivityRecord(Base):
    """An immutable, user-scoped account or content activity entry.

    Attributes:
        id: Activity row identifier.
        event_id: Unique source event identifier for idempotency.
        user_id: User whose timeline contains the record.
        actor_user_id: User who initiated the event, when known.
        action: Stable activity action key.
        details: Safe contextual details, without secrets.
        occurred_at: Time the source event occurred.
        actor: Actor user record, if it still exists.
    """

    __tablename__ = "user_activity"
    __table_args__ = (
        Index("ix_user_activity_user_occurred", "user_id", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[UUID] = mapped_column(Uuid, unique=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
    )
    actor_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    action: Mapped[str] = mapped_column(String(100))
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    actor: Mapped[User | None] = relationship(
        foreign_keys=[actor_user_id],
        lazy="joined",
    )

    @property
    def actor_name(self) -> str | None:
        """Return the actor's current display name, if the account remains.

        Returns:
            Display name of the actor, or ``None`` for system/deleted actors.
        """
        return self.actor.name if self.actor is not None else None
