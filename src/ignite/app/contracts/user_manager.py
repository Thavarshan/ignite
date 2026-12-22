"""User manager contract.

This module implements the user manager contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.user import User
    from ignite.app.pagination.page import Page


@runtime_checkable
class UserManager(Protocol):
    """Application operations for managing users.

    Implementations of this protocol provide these operations.
    """

    async def list(self, page: Page | None = None) -> Sequence[User]:
        """Return every user, or one page of them.

        Args:
            page: Window to return, or ``None`` for every user.

        Returns:
            The users, ordered by identifier.
        """
        ...

    async def get(
        self,
        user_id: int,
        *,
        for_update: bool = False,
    ) -> User:
        """Return the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The user with ``user_id``.
        """
        ...

    async def authenticate(self, *, email: str, password: str) -> User:
        """Return the user matching ``email`` and ``password``.

        Args:
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            The user matching ``email`` and ``password``.
        """
        ...

    async def get_by_username(
        self,
        username: str,
        *,
        for_update: bool = False,
    ) -> User:
        """Return the user with ``username``.

        Args:
            username: Username of the user.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The user with ``username``.
        """
        ...

    async def create(
        self,
        *,
        name: str,
        email: str,
        password: str,
        invitation_pending: bool = False,
    ) -> User:
        """Create and return a user.

        Args:
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.
            invitation_pending: Whether the user still has to set a password.

        Returns:
            A user.
        """
        ...

    async def update(
        self,
        user_id: int,
        *,
        name: str | None = None,
        email: str | None = None,
        password: str | None = None,
    ) -> User:
        """Update and return a user.

        Args:
            user_id: Identifier of the user.
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            A user.
        """
        ...

    async def delete(self, user_id: int) -> None:
        """Delete the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
        """
        ...

    async def issue_setup_token(self, user_id: int) -> str:
        """Issue a single-use password setup token for the user.

        Args:
            user_id: Identifier of the user.

        Returns:
            The raw token to place in the invitation link.
        """
        ...

    async def complete_setup(self, *, token: str, password: str) -> User:
        """Set the password of the user holding ``token`` and use the token up.

        Args:
            token: Raw setup token from the invitation link.
            password: New password chosen by the user.

        Returns:
            The updated user.
        """
        ...

    async def request_password_reset(self, email: str) -> None:
        """Queue reset instructions for an eligible account, if one exists.

        Args:
            email: Email address supplied by the unauthenticated user.
        """
        ...

    async def issue_password_reset_token(self, user_id: int) -> str:
        """Issue a single-use password reset token for ``user_id``.

        Args:
            user_id: Identifier of the account to reset.

        Returns:
            The raw token to include in the reset email.
        """
        ...

    async def complete_password_reset(
        self,
        *,
        token: str,
        password: str,
    ) -> User:
        """Set a new password and consume the reset token atomically.

        Args:
            token: Raw reset token from the email link.
            password: New password chosen by the user.

        Returns:
            The updated user.
        """
        ...

    async def revoke_tokens(self, user_id: int) -> None:
        """Invalidate every outstanding token for the user.

        Args:
            user_id: Identifier of the user.
        """
        ...
