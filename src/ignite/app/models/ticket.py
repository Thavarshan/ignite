"""Support ticket domain model.

Relationships keep ticket conversations separate from forum threads.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 — SQLAlchemy resolves mapped types.
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.app.enums.ticket_priority import TicketPriority
from ignite.app.enums.ticket_status import TicketStatus
from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.ticket_conversation import TicketConversation
    from ignite.app.models.ticket_status_history import TicketStatusHistory
    from ignite.app.models.user import User


class Ticket(HasTimestamps, Base):
    """A customer support request, separate from public forum threads.

    The generated integer primary key is also the globally unique ticket
    number. This keeps number allocation atomic and avoids a second sequence.
    """

    __tablename__ = "tickets"
    __table_args__ = (
        Index("ix_tickets_status_created_at", "status", "created_at"),
        Index("ix_tickets_assigned_to_status", "assigned_to_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    requester_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    assigned_to_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        default=None,
    )
    title: Mapped[str] = mapped_column(String(255))
    category: Mapped[str | None] = mapped_column(String(100), default=None)
    team: Mapped[str | None] = mapped_column(String(100), default=None)
    source: Mapped[str] = mapped_column(
        String(32),
        default="portal",
        server_default="portal",
    )
    status: Mapped[str] = mapped_column(
        String(32),
        default=TicketStatus.OPEN,
        server_default=TicketStatus.OPEN.value,
    )
    priority: Mapped[str] = mapped_column(
        String(32),
        default=TicketPriority.NORMAL,
        server_default=TicketPriority.NORMAL.value,
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )

    requester: Mapped[User] = relationship(
        foreign_keys=[requester_id],
        lazy="selectin",
    )
    assigned_to: Mapped[User | None] = relationship(
        foreign_keys=[assigned_to_id],
        lazy="selectin",
    )
    conversation: Mapped[TicketConversation] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
        lazy="selectin",
        uselist=False,
    )
    status_history: Mapped[list[TicketStatusHistory]] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="TicketStatusHistory.id",
    )
