"""Immutable ticket status transition record.

Relationships keep ticket conversations separate from forum threads.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 — SQLAlchemy resolves mapped types.
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.ticket import Ticket
    from ignite.app.models.user import User


class TicketStatusHistory(Base):
    """Record the actor and reason for each ticket status transition.

    Relationships keep ticket conversations separate from forum threads.
    """

    __tablename__ = "ticket_status_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("tickets.id", ondelete="CASCADE"),
        index=True,
    )
    actor_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        default=None,
    )
    from_status: Mapped[str | None] = mapped_column(String(32), default=None)
    to_status: Mapped[str] = mapped_column(String(32))
    reason: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    ticket: Mapped[Ticket] = relationship(back_populates="status_history")
    actor: Mapped[User | None] = relationship(lazy="selectin")
