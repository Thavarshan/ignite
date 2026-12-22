"""User repository contract.

This module implements the user repository contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.user import User
    from ignite.app.pagination.page import Page


@runtime_checkable
class UserRepository(Protocol):
    """Persistence operations required by the user domain.

    Implementations of this protocol provide these operations.
    """

    async def find(
        self,
        identifier: int,
        *,
        for_update: bool = False,
    ) -> User | None:
        """Return the user with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The user with ``identifier`` or ``None``.
        """
        ...

    async def find_by_email(self, email: str) -> User | None:
        """Return the user with ``email`` or ``None``.

        Args:
            email: Email address.

        Returns:
            The user with ``email`` or ``None``.
        """
        ...

    async def all(self, page: Page | None = None) -> Sequence[User]:
        """Return every user, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every user.

        Returns:
            The users, ordered by identifier.
        """
        ...

    async def add(self, instance: User) -> User:
        """Persist and return ``instance``.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance``.
        """
        ...

    async def save(self, instance: User) -> User:
        """Flush changes to ``instance`` and return it.

        Args:
            instance: Model instance to persist.

        Returns:
            Changes to ``instance`` and return it.
        """
        ...

    async def delete(self, instance: User) -> None:
        """Delete ``instance``.

        Args:
            instance: Model instance to persist.
        """
        ...

    async def find_by_username(self, username: str) -> User | None:
        """Return the user with ``username`` or ``None``.

        Args:
            username: Username of the user.

        Returns:
            The user with ``username`` or ``None``.
        """
        ...

    async def find_by_setup_token_hash(self, token_hash: str) -> User | None:
        """Return the user holding the setup token hash, or ``None``.

        Args:
            token_hash: SHA-256 hash of the setup token.

        Returns:
            The user holding ``token_hash`` or ``None``.
        """
        ...

    async def find_by_password_reset_token_hash(
        self,
        token_hash: str,
        *,
        for_update: bool = False,
    ) -> User | None:
        """Return the user holding the reset token hash, or ``None``.

        Args:
            token_hash: SHA-256 hash of the password reset token.
            for_update: Lock the matching row until the transaction ends.

        Returns:
            The user holding ``token_hash``, or ``None``.
        """
        ...

    async def username_exists(self, username: str) -> bool:
        """Report whether ``username`` is already taken.

        Args:
            username: Username to check.

        Returns:
            Whether the condition holds.
        """
        ...

    async def email_exists(self, email: str) -> bool:
        """Report whether ``email`` is already registered.

        Args:
            email: Email address.

        Returns:
            Whether the condition holds.
        """
        ...
