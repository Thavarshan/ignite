"""Message or private note in a support ticket conversation.

Relationships keep ticket conversations separate from forum threads.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.ticket_conversation import TicketConversation
    from ignite.app.models.user import User


class TicketMessage(HasTimestamps, Base):
    """A customer-visible message or staff-only internal note.

    Relationships keep ticket conversations separate from forum threads.
    """

    __tablename__ = "ticket_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ticket_conversations.id", ondelete="CASCADE"),
        index=True,
    )
    author_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        default=None,
    )
    body: Mapped[str] = mapped_column(Text)
    is_internal: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
    )

    conversation: Mapped[TicketConversation] = relationship(
        back_populates="messages",
    )
    author: Mapped[User | None] = relationship(lazy="selectin")
