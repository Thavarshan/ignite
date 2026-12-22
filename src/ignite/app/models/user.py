"""User model.

This module implements the user model.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.channel import Channel
    from ignite.app.models.reply import Reply
    from ignite.app.models.role import Role
    from ignite.app.models.thread import Thread


class User(HasTimestamps, Base):
    """A registered user.

    Attributes:
        id: Mapped supplied by the caller.
        name: Name of the record.
        email: Email address.
        password: Password supplied by the caller.
        token_version: Mapped supplied by the caller.
        channels: Channels created by the user.
        threads: Threads opened by the user.
        replies: Replies posted by the user.
        roles: Roles assigned to the user.
        assigned_threads: Support threads assigned to the user.
    """

    __tablename__ = "users"

    # Access information attached by the auth service when a token
    # is resolved; class-level defaults mean "not attached".
    role_slugs: frozenset[str] = frozenset()
    permission_names: frozenset[str] = frozenset()

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    username: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))
    token_version: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
    )
    setup_token_hash: Mapped[str | None] = mapped_column(
        String(64),
        unique=True,
        index=True,
        default=None,
    )
    setup_token_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )
    password_reset_token_hash: Mapped[str | None] = mapped_column(
        String(64),
        unique=True,
        index=True,
        default=None,
    )
    password_reset_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )
    invitation_pending: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
    )

    channels: Mapped[list["Channel"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    threads: Mapped[list["Thread"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys="Thread.user_id",
    )
    replies: Mapped[list["Reply"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    roles: Mapped[list["Role"]] = relationship(
        secondary="role_user",
        back_populates="users",
        lazy="selectin",
    )
    assigned_threads: Mapped[list["Thread"]] = relationship(
        back_populates="assigned_to",
        foreign_keys="Thread.assigned_to_id",
    )
