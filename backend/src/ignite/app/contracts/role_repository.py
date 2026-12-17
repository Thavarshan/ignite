"""Role repository contract.

This module implements the role repository contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.role import Role
    from ignite.app.pagination.page import Page


@runtime_checkable
class RoleRepository(Protocol):
    """Persistence operations for roles.

    Implementations of this protocol provide these operations.
    """

    async def find(
        self,
        identifier: int,
        *,
        for_update: bool = False,
    ) -> Role | None:
        """Return the role with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The role with ``identifier`` or ``None``.
        """
        ...

    async def find_by_slug(self, slug: str) -> Role | None:
        """Return the role with ``slug`` or ``None``.

        Args:
            slug: Slug to look up.

        Returns:
            The role with ``slug`` or ``None``.
        """
        ...

    async def all(self, page: Page | None = None) -> Sequence[Role]:
        """Return the records, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every record.

        Returns:
            The records, ordered by identifier.
        """
        ...

    async def first(self) -> Role | None:
        """Return the first role, if any.

        Returns:
            The first role, if any.
        """
        ...

    async def add(self, instance: Role) -> Role:
        """Persist and return ``instance``.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance``.
        """
        ...

    async def save(self, instance: Role) -> Role:
        """Flush changes to ``instance`` and return it.

        Args:
            instance: Model instance to persist.

        Returns:
            Changes to ``instance`` and return it.
        """
        ...

    async def delete(self, instance: Role) -> None:
        """Delete ``instance``.

        Args:
            instance: Model instance to persist.
        """
        ...

    async def slug_exists(self, slug: str) -> bool:
        """Report whether ``slug`` is already taken.

        Args:
            slug: Slug to look up.

        Returns:
            Whether the condition holds.
        """
        ...

    async def user_ids_for_slug(self, slug: str) -> list[int]:
        """Return identifiers of users assigned to the role with ``slug``.

        Args:
            slug: Slug to look up.

        Returns:
            Identifiers of the users assigned to the role.
        """
        ...

    async def for_user(self, user_id: int) -> list[Role]:
        """Return every role assigned to the user with ``user_id``.

        Args:
            user_id: Identifier of the user.

        Returns:
            Every role assigned to the user.
        """
        ...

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
        ...

    async def detach_from_user(self, user_id: int, role_id: int) -> None:
        """Remove the role with ``role_id`` from the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
            role_id: Identifier of the role.
        """
        ...
