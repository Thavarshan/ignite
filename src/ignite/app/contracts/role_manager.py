"""Role manager contract.

This module implements the role manager contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.role import Role
    from ignite.app.pagination.page import Page


@runtime_checkable
class RoleManager(Protocol):
    """Application operations for managing roles.

    Implementations of this protocol provide these operations.
    """

    async def list(self, page: Page | None = None) -> Sequence[Role]:
        """Return the roles, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every role.

        Returns:
            The roles, ordered by identifier.
        """
        ...

    async def get(
        self,
        role_id: int,
        *,
        for_update: bool = False,
    ) -> Role:
        """Return the role with ``role_id``.

        Args:
            role_id: Identifier of the role.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The role with ``role_id``.
        """
        ...

    async def create(
        self,
        *,
        name: str,
        description: str | None = None,
    ) -> Role:
        """Create and return a role with a generated slug.

        Args:
            name: Name of the record.
            description: Description of the role.

        Returns:
            A new role with a generated slug.
        """
        ...

    async def update(
        self,
        role_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Role:
        """Update and return the role with ``role_id``.

        Args:
            role_id: Identifier of the role.
            name: Name of the record.
            description: Description of the role.

        Returns:
            The updated role.
        """
        ...

    async def delete(self, role_id: int) -> None:
        """Delete the role with ``role_id``.

        Args:
            role_id: Identifier of the role.
        """
        ...

    async def list_for_user(self, user_id: int) -> Sequence[Role]:
        """Return every role assigned to the user with ``user_id``.

        Args:
            user_id: Identifier of the user.

        Returns:
            Every role assigned to the user.
        """
        ...

    async def sync_roles(
        self,
        user_id: int,
        role_ids: Sequence[int],
        *,
        actor_user_id: int | None = None,
    ) -> Sequence[Role]:
        """Replace the roles assigned to the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
            role_ids: Identifiers of the roles to assign.
            actor_user_id: Identifier of the user making the change.

        Returns:
            Every role assigned to the user afterwards.
        """
        ...

    async def detach_role(
        self,
        user_id: int,
        role_id: int,
        *,
        actor_user_id: int | None = None,
    ) -> None:
        """Remove the role with ``role_id`` from the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
            role_id: Identifier of the role.
            actor_user_id: Identifier of the user making the change.
        """
        ...
