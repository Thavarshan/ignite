"""Role model.

This module implements the role model.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    Column,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.permission import Permission
    from ignite.app.models.user import User

role_user = Table(
    "role_user",
    Base.metadata,
    Column[int](
        "user_id",
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column[int](
        "role_id",
        Integer,
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Index("ix_role_user_role_id", "role_id"),
)


class Role(HasTimestamps, Base):
    """A role that may be assigned to users.

    Attributes:
        id: Mapped supplied by the caller.
        name: Name of the record.
        slug: Unique slug identifying the role.
        description: Description of the role.
        users: Users assigned to the role.
        permissions: Permissions granted to the role.
    """

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    slug: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
    )
    description: Mapped[str | None] = mapped_column(Text, default=None)
    users: Mapped[list[User]] = relationship(
        secondary=role_user,
        back_populates="roles",
        lazy="selectin",
    )
    permissions: Mapped[list[Permission]] = relationship(
        secondary="role_permission",
        back_populates="roles",
        lazy="selectin",
    )
