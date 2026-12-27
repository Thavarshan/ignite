"""Private conversation associated with a support ticket.

Relationships keep ticket conversations separate from forum threads.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.ticket import Ticket
    from ignite.app.models.ticket_message import TicketMessage


class TicketConversation(HasTimestamps, Base):
    """One support conversation, distinct from a public forum thread.

    Relationships keep ticket conversations separate from forum threads.
    """

    __tablename__ = "ticket_conversations"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("tickets.id", ondelete="CASCADE"),
        unique=True,
        index=True,
    )
    ticket: Mapped[Ticket] = relationship(back_populates="conversation")
    messages: Mapped[list[TicketMessage]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="TicketMessage.id",
    )
