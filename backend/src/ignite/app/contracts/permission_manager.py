"""Permission manager contract.

This module implements the permission manager contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.permission import Permission
    from ignite.app.pagination.page import Page


@runtime_checkable
class PermissionManager(Protocol):
    """Application operations for managing permissions.

    Implementations of this protocol provide these operations.
    """

    async def list(self, page: Page | None = None) -> Sequence[Permission]:
        """Return the permissions, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every permission.

        Returns:
            The permissions, ordered by identifier.
        """
        ...

    async def first(self) -> Permission:
        """Return the first permission, raising when none exist.

        Returns:
            The first permission, raising when none exist.
        """
        ...

    async def get(
        self,
        permission_id: int,
        *,
        for_update: bool = False,
    ) -> Permission:
        """Return the permission with ``permission_id``.

        Args:
            permission_id: Identifier of the permission.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The permission with ``permission_id``.
        """
        ...

    async def create(
        self,
        *,
        name: str,
        description: str | None = None,
    ) -> Permission:
        """Create and return a permission from ``name``.

        The name must be ``<resource>:<action>``; the resource and
        action are derived from it.

        Args:
            name: Full permission name, such as ``users:read``.
            description: Description of the permission.

        Returns:
            A new permission with its resource and action derived.
        """
        ...

    async def update(
        self,
        permission_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Permission:
        """Update and return the permission with ``permission_id``.

        Args:
            permission_id: Identifier of the permission.
            name: Full permission name, such as ``users:read``.
            description: Description of the permission.

        Returns:
            The updated permission.
        """
        ...

    async def delete(self, permission_id: int) -> None:
        """Delete the permission with ``permission_id``.

        Args:
            permission_id: Identifier of the permission.
        """
        ...

    async def list_for_role(self, role_id: int) -> Sequence[Permission]:
        """Return every permission granted to the role with ``role_id``.

        Args:
            role_id: Identifier of the role.

        Returns:
            Every permission granted to the role.
        """
        ...

    async def sync_permissions(
        self,
        role_id: int,
        permission_ids: Sequence[int],
    ) -> Sequence[Permission]:
        """Replace the permissions granted to the role with ``role_id``.

        Args:
            role_id: Identifier of the role.
            permission_ids: Identifiers of the permissions to grant.

        Returns:
            Every permission granted to the role afterwards.
        """
        ...

    async def detach_permission(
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

    async def list_for_user(self, user_id: int) -> Sequence[Permission]:
        """Return every permission granted through the user's roles.

        Args:
            user_id: Identifier of the user.

        Returns:
            Every permission granted to the user, without duplicates.
        """
        ...
