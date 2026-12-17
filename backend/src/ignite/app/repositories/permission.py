"""SQLAlchemy permission repository.

This module implements the sQLAlchemy permission repository.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import delete, insert, select

from ignite.app.contracts.permission_repository import PermissionRepository
from ignite.app.models.permission import Permission, role_permission
from ignite.app.models.role import role_user
from ignite.app.repositories.repository import Repository

if TYPE_CHECKING:
    from collections.abc import Sequence


class SqlPermissionRepository(Repository[Permission], PermissionRepository):
    """SQLAlchemy persistence operations for permissions.

    Implements the permission repository contract on the request-scoped session.
    """

    model = Permission

    async def find_by_name(self, name: str) -> Permission | None:
        """Return the permission with ``name`` or ``None``.

        Args:
            name: Name to look up.

        Returns:
            The permission with ``name`` or ``None``.
        """
        result = await self.session.scalars(
            select(Permission).where(Permission.name == name),
        )
        return result.one_or_none()

    async def name_exists(self, name: str) -> bool:
        """Report whether ``name`` is already taken.

        Args:
            name: Name to look up.

        Returns:
            Whether the condition holds.
        """
        return await self.find_by_name(name) is not None

    async def user_ids_for_permission(self, permission_id: int) -> list[int]:
        """Return identifiers of users holding the permission via any role.

        Args:
            permission_id: Identifier of the permission.

        Returns:
            Distinct identifiers of the users holding the permission.
        """
        user_ids: list[int] = list(
            (
                await self.session.scalars(
                    select(role_user.c.user_id)
                    .join(
                        role_permission,
                        role_permission.c.role_id == role_user.c.role_id,
                    )
                    .where(role_permission.c.permission_id == permission_id)
                    .distinct()
                    .order_by(role_user.c.user_id),
                )
            ).all(),
        )
        return user_ids

    async def for_role(self, role_id: int) -> list[Permission]:
        """Return every permission granted to the role with ``role_id``.

        Args:
            role_id: Identifier of the role.

        Returns:
            Every permission granted to the role.
        """
        result = await self.session.scalars(
            select(Permission)
            .join(
                role_permission,
                role_permission.c.permission_id == Permission.id,
            )
            .where(role_permission.c.role_id == role_id)
            .order_by(Permission.created_at.desc(), Permission.id.desc()),
        )
        return list(result.all())

    async def for_user(self, user_id: int) -> list[Permission]:
        """Return every permission granted through the user's roles.

        Args:
            user_id: Identifier of the user.

        Returns:
            Every permission granted to the user, without duplicates.
        """
        result = await self.session.scalars(
            select(Permission)
            .join(
                role_permission,
                role_permission.c.permission_id == Permission.id,
            )
            .join(
                role_user,
                role_user.c.role_id == role_permission.c.role_id,
            )
            .where(role_user.c.user_id == user_id)
            .distinct()
            .order_by(Permission.name),
        )
        return list(result.all())

    async def replace_for_role(
        self,
        role_id: int,
        permission_ids: Sequence[int],
    ) -> None:
        """Replace the permissions granted to the role with ``role_id``.

        Args:
            role_id: Identifier of the role.
            permission_ids: Identifiers of the permissions to grant.
        """
        async with self.transaction():
            await self.session.execute(
                delete(role_permission).where(
                    role_permission.c.role_id == role_id,
                ),
            )
            for permission_id in permission_ids:
                await self.session.execute(
                    insert(role_permission).values(
                        role_id=role_id,
                        permission_id=permission_id,
                    ),
                )

    async def detach_from_role(
        self,
        role_id: int,
        permission_id: int,
    ) -> None:
        """Remove the permission with ``permission_id`` from the role.

        Args:
            role_id: Identifier of the role.
            permission_id: Identifier of the permission.
        """
        async with self.transaction():
            await self.session.execute(
                delete(role_permission).where(
                    role_permission.c.role_id == role_id,
                    role_permission.c.permission_id == permission_id,
                ),
            )
