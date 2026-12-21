"""Channel model.

This module implements the channel model.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.thread import Thread
    from ignite.app.models.user import User


class Channel(HasTimestamps, Base):
    """A forum channel grouping related threads.

    Attributes:
        id: Mapped supplied by the caller.
        name: Name of the record.
        slug: Unique slug identifying the channel.
        description: Description of the channel.
        user_id: Identifier of the user who created the channel.
        user: User who created the channel.
        threads: Threads belonging to the channel.
    """

    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    slug: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
    )
    description: Mapped[str | None] = mapped_column(Text, default=None)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    user: Mapped[User] = relationship(back_populates="channels")
    threads: Mapped[list[Thread]] = relationship(
        back_populates="channel",
        cascade="all, delete-orphan",
    )
