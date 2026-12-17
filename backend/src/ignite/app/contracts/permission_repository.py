"""Permission repository contract.

This module implements the permission repository contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.permission import Permission
    from ignite.app.pagination.page import Page


@runtime_checkable
class PermissionRepository(Protocol):
    """Persistence operations for permissions.

    Implementations of this protocol provide these operations.
    """

    async def find(
        self,
        identifier: int,
        *,
        for_update: bool = False,
    ) -> Permission | None:
        """Return the permission with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The permission with ``identifier`` or ``None``.
        """
        ...

    async def find_by_name(self, name: str) -> Permission | None:
        """Return the permission with ``name`` or ``None``.

        Args:
            name: Name to look up.

        Returns:
            The permission with ``name`` or ``None``.
        """
        ...

    async def all(self, page: Page | None = None) -> Sequence[Permission]:
        """Return the records, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every record.

        Returns:
            The records, ordered by identifier.
        """
        ...

    async def first(self) -> Permission | None:
        """Return the first permission, if any.

        Returns:
            The first permission, if any.
        """
        ...

    async def add(self, instance: Permission) -> Permission:
        """Persist and return ``instance``.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance``.
        """
        ...

    async def save(self, instance: Permission) -> Permission:
        """Flush changes to ``instance`` and return it.

        Args:
            instance: Model instance to persist.

        Returns:
            Changes to ``instance`` and return it.
        """
        ...

    async def delete(self, instance: Permission) -> None:
        """Delete ``instance``.

        Args:
            instance: Model instance to persist.
        """
        ...

    async def name_exists(self, name: str) -> bool:
        """Report whether ``name`` is already taken.

        Args:
            name: Name to look up.

        Returns:
            Whether the condition holds.
        """
        ...

    async def for_role(self, role_id: int) -> list[Permission]:
        """Return every permission granted to the role with ``role_id``.

        Args:
            role_id: Identifier of the role.

        Returns:
            Every permission granted to the role.
        """
        ...

    async def for_user(self, user_id: int) -> list[Permission]:
        """Return every permission granted through the user's roles.

        Args:
            user_id: Identifier of the user.

        Returns:
            Every permission granted to the user, without duplicates.
        """
        ...

    async def user_ids_for_permission(self, permission_id: int) -> list[int]:
        """Return identifiers of users holding the permission via any role.

        Args:
            permission_id: Identifier of the permission.

        Returns:
            Distinct identifiers of the users holding the permission.
        """
        ...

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
        ...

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
        ...
