"""Permission model.

This module implements the permission model.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    Column,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ignite.app.concerns import HasTimestamps
from ignite.app.enums.resource import Resource
from ignite.database import Base

if TYPE_CHECKING:
    from ignite.app.models.role import Role

role_permission = Table(
    "role_permission",
    Base.metadata,
    Column[int](
        "role_id",
        Integer,
        ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column[int](
        "permission_id",
        Integer,
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Index("ix_role_permission_permission_id", "permission_id"),
)


class Permission(HasTimestamps, Base):
    """A permission granting an action on a resource.

    Attributes:
        id: Mapped supplied by the caller.
        name: Full permission name, such as ``users:read``.
        resource: Resource the permission targets.
        action: Action granted, such as ``read``.
        description: Description of the permission.
        roles: Roles granted the permission.
    """

    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
    )
    resource: Mapped[Resource] = mapped_column(
        Enum(Resource, name="resources", native_enum=False),
        index=True,
    )
    action: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    roles: Mapped[list[Role]] = relationship(
        secondary=role_permission,
        back_populates="permissions",
        lazy="selectin",
    )
