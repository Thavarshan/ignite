"""Thread model.

This module implements the thread model.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.channel import Channel
    from ignite.app.models.reply import Reply
    from ignite.app.models.user import User


class Thread(HasTimestamps, Base):
    """A discussion thread opened inside a channel.

    Attributes:
        id: Mapped supplied by the caller.
        channel_id: Identifier of the channel.
        user_id: Identifier of the user who opened the thread.
        title: Title of the thread.
        slug: Unique slug identifying the thread.
        body: Body text of the opening post.
        assigned_to_id: Identifier of the agent assigned to the thread.
        channel: Channel the thread belongs to.
        user: User who opened the thread.
        assigned_to: Agent assigned to the thread.
        replies: Replies belonging to the thread.
    """

    __tablename__ = "threads"

    id: Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("channels.id", ondelete="CASCADE"),
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255))
    slug: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
    )
    body: Mapped[str] = mapped_column(Text)
    assigned_to_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        default=None,
    )
    channel: Mapped[Channel] = relationship(
        back_populates="threads",
        lazy="selectin",
    )
    user: Mapped[User] = relationship(
        back_populates="threads",
        foreign_keys="Thread.user_id",
        lazy="selectin",
    )
    assigned_to: Mapped[User | None] = relationship(
        back_populates="assigned_threads",
        foreign_keys="Thread.assigned_to_id",
        lazy="selectin",
    )
    replies: Mapped[list[Reply]] = relationship(
        back_populates="thread",
        cascade="all, delete-orphan",
    )
