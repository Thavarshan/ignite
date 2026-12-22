"""User service.

This module implements the user service.
"""

import hashlib
import secrets
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from ignite.app.cache.invalidation import forget_user_snapshot
from ignite.app.concerns import DispatchesEvents
from ignite.app.contracts.cache import Cache
from ignite.app.contracts.event_dispatcher import (
    EventDispatcher,
)
from ignite.app.contracts.hasher import Hasher
from ignite.app.contracts.role_repository import (
    RoleRepository,
)
from ignite.app.contracts.user_manager import UserManager
from ignite.app.contracts.user_repository import (
    UserRepository,
)
from ignite.app.enums.role import Role as RoleName
from ignite.app.events import (
    PasswordChanged,
    PasswordResetRequested,
    UserDeleted,
    UserUpdated,
)
from ignite.app.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidPasswordResetTokenError,
    InvalidSetupTokenError,
    UserNotFoundError,
)
from ignite.app.models.user import User
from ignite.app.pagination.page import Page
from ignite.app.support.administrators import ensure_another_administrator
from ignite.app.support.hashing import BcryptHasher
from ignite.app.support.lookup import require_found
from ignite.app.support.repository import Config
from ignite.app.support.slug import unique_slug
from ignite.app.support.transactions import translating_integrity_errors

_UNKNOWN_USER_HASH = BcryptHasher().hash("unknown-user")


SETUP_TOKEN_TTL = timedelta(hours=72)


def hash_setup_token(token: str) -> str:
    """Return the SHA-256 hash stored in place of a setup token.

    Args:
        token: Raw setup token.

    Returns:
        The hexadecimal SHA-256 digest of ``token``.
    """
    return hashlib.sha256(token.encode()).hexdigest()


def hash_password_reset_token(token: str) -> str:
    """Return the SHA-256 hash stored in place of a password reset token.

    Args:
        token: Raw password reset token.

    Returns:
        The hexadecimal SHA-256 digest of ``token``.
    """
    return hashlib.sha256(token.encode()).hexdigest()


class UserService(DispatchesEvents, UserManager):
    """Business logic for managing users.

    Attributes:
        users: User repository.
        hasher: Password hasher.
        events: Event dispatcher.
        cache: Cache holding user snapshots, when configured.
    """

    def __init__(
        self,
        users: UserRepository,
        hasher: Hasher,
        events: EventDispatcher,
        roles: RoleRepository,
        config: Config,
        cache: Cache | None = None,
    ) -> None:
        """Store the repository, hasher, dispatcher and cache.

        Args:
            users: User repository.
            hasher: Password hasher.
            events: Event dispatcher.
            roles: Role repository.
            cache: Cache holding user snapshots, when configured.
            config: Application settings.
        """
        self.users: UserRepository = users
        self.hasher: Hasher = hasher
        self.events: EventDispatcher = events
        self.roles: RoleRepository = roles
        self.cache: Cache | None = cache
        self.config = config

    async def list(self, page: Page | None = None) -> Sequence[User]:
        """Return every user, or one page of them.

        Args:
            page: Window to return, or ``None`` for every user.

        Returns:
            The users, ordered by identifier.
        """
        return await self.users.all(page)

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
        return require_found(
            await self.users.find(user_id, for_update=for_update),
            lambda: UserNotFoundError(user_id),
        )

    async def get_by_username(
        self,
        username: str,
        *,
        for_update: bool = False,
    ) -> User:
        """Return the user with ``username``.

        Args:
            username: Username of the user.
            for_update: Lock the row until the transaction ends.

        Returns:
            The user with ``username``.
        """
        user = require_found(
            await self.users.find_by_username(username),
            UserNotFoundError,
        )
        return await self.get(user.id, for_update=for_update)

    async def authenticate(self, *, email: str, password: str) -> User:
        """Return the user matching ``email`` and ``password``.

        Args:
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            The user matching ``email`` and ``password``.
        """
        user = await self.users.find_by_email(email)
        if user is None:
            self.hasher.verify(password, _UNKNOWN_USER_HASH)
            raise InvalidCredentialsError
        if not self.hasher.verify(password, user.password):
            raise InvalidCredentialsError
        return user

    async def create(
        self,
        *,
        name: str,
        email: str,
        password: str,
        invitation_pending: bool = False,
    ) -> User:
        """Create a new user after checking the email is free.

        Args:
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.
            invitation_pending: Whether the user still has to set a password.

        Returns:
            A new user after checking the email is free.
        """
        if await self.users.email_exists(email):
            raise EmailAlreadyRegisteredError(email)
        username = await unique_slug(
            name,
            self.users.username_exists,
            fallback="user",
        )
        user = User(
            name=name,
            username=username,
            email=email,
            password=self.hasher.hash(password),
            invitation_pending=invitation_pending,
        )
        return await self._persist(user)

    async def update(
        self,
        user_id: int,
        *,
        name: str | None = None,
        email: str | None = None,
        password: str | None = None,
    ) -> User:
        """Update the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            The user with ``user_id``.
        """
        user = await self.get(user_id)
        if email is not None and email != user.email:
            if await self.users.email_exists(email):
                raise EmailAlreadyRegisteredError(email)
            user.email = email
        if name is not None:
            user.name = name
        if password is not None:
            user.password = self.hasher.hash(password)
            user.token_version = (user.token_version or 0) + 1
        user = await self._persist(user)
        await forget_user_snapshot(self.cache, user.id)
        await self.dispatch(
            UserUpdated(
                user_id=user.id,
                name=user.name,
                email=user.email,
            ),
        )
        if password is not None:
            await self.dispatch(
                PasswordChanged(
                    user_id=user.id,
                    method="profile",
                ),
            )
        return user

    async def issue_setup_token(self, user_id: int) -> str:
        """Issue a single-use password setup token for the user.

        Args:
            user_id: Identifier of the user.

        Returns:
            The raw token to place in the invitation link.
        """
        user = await self.get(user_id)
        token = secrets.token_urlsafe(32)
        user.setup_token_hash = hash_setup_token(token)
        user.setup_token_expires_at = datetime.now(UTC) + SETUP_TOKEN_TTL
        await self.users.save(user)
        return token

    async def complete_setup(self, *, token: str, password: str) -> User:
        """Set the password of the user holding ``token`` and use the token up.

        Args:
            token: Raw setup token from the invitation link.
            password: New password chosen by the user.

        Returns:
            The updated user.

        Raises:
            InvalidSetupTokenError: The token is unknown, used or expired.
        """
        user = await self.users.find_by_setup_token_hash(
            hash_setup_token(token),
        )
        if (
            user is None
            or user.setup_token_expires_at is None
            or user.setup_token_expires_at <= datetime.now(UTC)
        ):
            raise InvalidSetupTokenError
        user.setup_token_hash = None
        user.setup_token_expires_at = None
        user.invitation_pending = False
        user.password = self.hasher.hash(password)
        user.token_version = (user.token_version or 0) + 1
        user = await self._persist(user)
        await forget_user_snapshot(self.cache, user.id)
        await self.dispatch(
            PasswordChanged(
                user_id=user.id,
                method="invitation_setup",
            ),
        )
        return user

    async def request_password_reset(self, email: str) -> None:
        """Queue a password reset for an eligible account, if it exists.

        Args:
            email: Address supplied by the unauthenticated user.
        """
        user = await self.users.find_by_email(email)
        if user is None or user.invitation_pending:
            return
        await self.dispatch(PasswordResetRequested(user_id=user.id))

    async def issue_password_reset_token(self, user_id: int) -> str:
        """Create a fresh hashed password reset token for ``user_id``.

        Args:
            user_id: Identifier of the account to reset.

        Returns:
            The raw token to include in the email link.
        """
        user = await self.get(user_id)
        token = secrets.token_urlsafe(32)
        user.password_reset_token_hash = hash_password_reset_token(token)
        ttl = self.config.require_int("auth.password_reset.ttl_seconds")
        user.password_reset_expires_at = datetime.now(UTC) + timedelta(
            seconds=ttl,
        )
        await self.users.save(user)
        return token

    async def complete_password_reset(
        self,
        *,
        token: str,
        password: str,
    ) -> User:
        """Set a new password and consume the reset token atomically.

        Args:
            token: Raw reset token from the email link.
            password: New password selected by the user.

        Returns:
            The updated account.

        Raises:
            InvalidPasswordResetTokenError: If the token is invalid or expired.
        """
        user = await self.users.find_by_password_reset_token_hash(
            hash_password_reset_token(token),
            for_update=True,
        )
        if (
            user is None
            or user.password_reset_expires_at is None
            or user.password_reset_expires_at <= datetime.now(UTC)
        ):
            raise InvalidPasswordResetTokenError
        user.password_reset_token_hash = None
        user.password_reset_expires_at = None
        user.setup_token_hash = None
        user.setup_token_expires_at = None
        user.password = self.hasher.hash(password)
        user.token_version = (user.token_version or 0) + 1
        user = await self._persist(user)
        await forget_user_snapshot(self.cache, user.id)
        await self.dispatch(
            PasswordChanged(
                user_id=user.id,
                method="password_reset",
            ),
        )
        return user

    async def revoke_tokens(self, user_id: int) -> None:
        """Invalidate every outstanding token for the user.

        Args:
            user_id: Identifier of the user.
        """
        user = await self.get(user_id)
        user.token_version = (user.token_version or 0) + 1
        await self.users.save(user)
        await forget_user_snapshot(self.cache, user.id)

    async def delete(self, user_id: int) -> None:
        """Delete the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
        """
        user = await self.get(user_id)
        user_id_value = user.id
        name = user.name
        email = user.email
        if RoleName.ADMIN.value in {
            role.slug for role in await self.roles.for_user(user_id_value)
        }:
            await ensure_another_administrator(self.roles, user_id_value)
        await self.users.delete(user)
        await forget_user_snapshot(self.cache, user_id_value)
        await self.dispatch(
            UserDeleted(
                user_id=user_id_value,
                name=name,
                email=email,
            ),
        )

    async def _persist(self, user: User) -> User:
        """Save ``user``, mapping a lost duplicate-email race to a 422."""
        async with translating_integrity_errors(
            lambda: EmailAlreadyRegisteredError(user.email),
        ):
            return await self.users.save(user)
