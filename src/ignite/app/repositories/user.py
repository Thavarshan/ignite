"""SQLAlchemy user repository.

This module implements the sQLAlchemy user repository.
"""

from __future__ import annotations

from sqlalchemy import select

from ignite.app.contracts.user_repository import UserRepository
from ignite.app.models.user import User
from ignite.app.repositories.repository import Repository


class SqlUserRepository(Repository[User], UserRepository):
    """SQLAlchemy persistence operations for users.

    Implements the user repository contract on the request-scoped session.
    """

    model = User

    async def find_by_email(self, email: str) -> User | None:
        """Return the user with ``email`` or ``None``.

        Args:
            email: Email address.

        Returns:
            The user with ``email`` or ``None``.
        """
        result = await self.session.scalars(
            select(User).where(User.email == email),
        )
        return result.one_or_none()

    async def find_by_setup_token_hash(self, token_hash: str) -> User | None:
        """Return the user holding the setup token hash, or ``None``.

        Args:
            token_hash: SHA-256 hash of the setup token.

        Returns:
            The user holding ``token_hash`` or ``None``.
        """
        result = await self.session.scalars(
            select(User).where(User.setup_token_hash == token_hash),
        )
        return result.one_or_none()

    async def find_by_password_reset_token_hash(
        self,
        token_hash: str,
        *,
        for_update: bool = False,
    ) -> User | None:
        """Return the user holding the reset token hash, or ``None``.

        Args:
            token_hash: SHA-256 digest stored on the user.
            for_update: Lock the matching row until the transaction ends.

        Returns:
            The matching user, or ``None``.
        """
        statement = select(User).where(
            User.password_reset_token_hash == token_hash,
        )
        if for_update:
            statement = statement.with_for_update()
        result = await self.session.scalars(statement)
        return result.one_or_none()

    async def find_by_username(self, username: str) -> User | None:
        """Return the user with ``username`` or ``None``.

        Args:
            username: Username of the user.

        Returns:
            The user with ``username`` or ``None``.
        """
        result = await self.session.scalars(
            select(User).where(User.username == username),
        )
        return result.one_or_none()

    async def username_exists(self, username: str) -> bool:
        """Report whether ``username`` is already taken.

        Args:
            username: Username to check.

        Returns:
            Whether the condition holds.
        """
        return await self.find_by_username(username) is not None

    async def email_exists(self, email: str) -> bool:
        """Report whether ``email`` is already registered.

        Args:
            email: Email address.

        Returns:
            Whether the condition holds.
        """
        return await self.find_by_email(email) is not None
