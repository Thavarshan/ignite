"""Reply model.

This module implements the reply model.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.thread import Thread
    from ignite.app.models.user import User


class Reply(HasTimestamps, Base):
    """A reply posted inside a thread.

    Attributes:
        id: Mapped supplied by the caller.
        thread_id: Identifier of the thread.
        user_id: Identifier of the user who posted the reply.
        body: Body text of the reply.
        thread: Thread the reply belongs to.
        user: User who posted the reply.
    """

    __tablename__ = "replies"

    id: Mapped[int] = mapped_column(primary_key=True)
    thread_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("threads.id", ondelete="CASCADE"),
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    body: Mapped[str] = mapped_column(Text)
    thread: Mapped[Thread] = relationship(back_populates="replies")
    user: Mapped[User] = relationship(back_populates="replies", lazy="selectin")
