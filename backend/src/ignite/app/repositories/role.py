"""SQLAlchemy role repository.

This module implements the sQLAlchemy role repository.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import delete, insert, select

from ignite.app.contracts.role_repository import RoleRepository
from ignite.app.models.role import Role, role_user
from ignite.app.repositories.repository import Repository

if TYPE_CHECKING:
    from collections.abc import Sequence


class SqlRoleRepository(Repository[Role], RoleRepository):
    """SQLAlchemy persistence operations for roles.

    Implements the role repository contract on the request-scoped session.
    """

    model = Role

    async def find_by_slug(self, slug: str) -> Role | None:
        """Return the role with ``slug`` or ``None``.

        Args:
            slug: Slug to look up.

        Returns:
            The role with ``slug`` or ``None``.
        """
        result = await self.session.scalars(
            select(Role).where(Role.slug == slug),
        )
        return result.one_or_none()

    async def slug_exists(self, slug: str) -> bool:
        """Report whether ``slug`` is already taken.

        Args:
            slug: Slug to look up.

        Returns:
            Whether the condition holds.
        """
        return await self.find_by_slug(slug) is not None

    async def user_ids_for_slug(self, slug: str) -> list[int]:
        """Return identifiers of users assigned to the role with ``slug``.

        Args:
            slug: Slug to look up.

        Returns:
            Identifiers of the users assigned to the role.
        """
        user_ids: list[int] = list(
            (
                await self.session.scalars(
                    select(role_user.c.user_id)
                    .join(Role, role_user.c.role_id == Role.id)
                    .where(Role.slug == slug)
                    .order_by(role_user.c.user_id),
                )
            ).all(),
        )
        return user_ids

    async def for_user(self, user_id: int) -> list[Role]:
        """Return every role assigned to the user with ``user_id``.

        Args:
            user_id: Identifier of the user.

        Returns:
            Every role assigned to the user.
        """
        result = await self.session.scalars(
            select(Role)
            .join(role_user, role_user.c.role_id == Role.id)
            .where(role_user.c.user_id == user_id)
            .order_by(Role.created_at.desc(), Role.id.desc()),
        )
        return list(result.all())

    async def replace_for_user(
        self,
        user_id: int,
        role_ids: Sequence[int],
    ) -> None:
        """Replace the roles assigned to the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
            role_ids: Identifiers of the roles to assign.
        """
        async with self.transaction():
            await self.session.execute(
                delete(role_user).where(
                    role_user.c.user_id == user_id,
                ),
            )
            for role_id in role_ids:
                await self.session.execute(
                    insert(role_user).values(
                        user_id=user_id,
                        role_id=role_id,
                    ),
                )

    async def detach_from_user(self, user_id: int, role_id: int) -> None:
        """Remove the role with ``role_id`` from the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
            role_id: Identifier of the role.
        """
        async with self.transaction():
            await self.session.execute(
                delete(role_user).where(
                    role_user.c.user_id == user_id,
                    role_user.c.role_id == role_id,
                ),
            )
