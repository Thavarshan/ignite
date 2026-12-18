"""Authentication service.

This module implements the authentication service.
"""

import json
import secrets

import structlog

from ignite.app.auth.result import AuthResult
from ignite.app.cache.keys import user_cache_key
from ignite.app.concerns import DispatchesEvents
from ignite.app.contracts.authenticator import Authenticator
from ignite.app.contracts.cache import Cache
from ignite.app.contracts.event_dispatcher import (
    EventDispatcher,
)
from ignite.app.contracts.permission_manager import (
    PermissionManager,
)
from ignite.app.contracts.role_manager import (
    RoleManager,
)
from ignite.app.contracts.token_service import (
    TokenService,
)
from ignite.app.contracts.user_manager import (
    UserManager,
)
from ignite.app.enums.role import Role
from ignite.app.events import (
    UserAuthenticated,
    UserInvited,
    UserLoggedOut,
    UserRegistered,
)
from ignite.app.exceptions import (
    InvalidTokenError,
    InvitationNotPendingError,
    RoleNotFoundError,
    UserNotFoundError,
)
from ignite.app.models.user import User
from ignite.app.policies.access import attach_permissions
from ignite.app.support.attempt import attempt
from ignite.app.support.err import Err
from ignite.app.support.ok import Ok

logger = structlog.get_logger(__name__)


class AuthService(DispatchesEvents, Authenticator):
    """Register and authenticate users, issuing JWT access tokens.

    Attributes:
        users: User repository.
        tokens: Token service supplied by the caller.
        events: Event dispatcher.
        roles: Role manager for attached role slugs.
        permissions: Permission manager for effective permissions.
        cache: Cache holding user snapshots, when configured.
        user_ttl: Lifetime of a cached user snapshot in seconds.
    """

    def __init__(
        self,
        users: UserManager,
        tokens: TokenService,
        events: EventDispatcher,
        *,
        roles: RoleManager,
        permissions: PermissionManager,
        cache: Cache | None = None,
    ) -> None:
        """Store the user manager, token issuer, dispatcher, repositories.

        Args:
            users: User repository.
            tokens: Token service supplied by the caller.
            events: Event dispatcher.
            roles: Role manager for attached role slugs.
            permissions: Permission manager for effective permissions.
            cache: Cache holding user snapshots, when configured.
        """
        self.users: UserManager = users
        self.tokens: TokenService = tokens
        self.events: EventDispatcher = events
        self.roles: RoleManager = roles
        self.permissions: PermissionManager = permissions
        self.cache: Cache | None = cache
        self.user_ttl = 60

    async def register(
        self,
        *,
        name: str,
        email: str,
        password: str,
        role: Role = Role.USER,
    ) -> AuthResult:
        """Register a user, assign ``role`` and return an access token.

        The default role assignment is skipped when the default
        role has not been seeded yet; an explicitly requested
        elevated role must exist.

        Args:
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.
            role: Predefined role assigned to the new user.

        Returns:
            A new user and return an access token.
        """
        user = await self.users.create(
            name=name,
            email=email,
            password=password,
        )
        await self._assign_role(user, role)
        await self.dispatch(
            UserRegistered(user_id=user.id, name=user.name, email=user.email),
        )
        return self._result(user)

    async def resend_invitation(self, user: User) -> None:
        """Issue a new invitation link and invalidate the previous one.

        Args:
            user: User still waiting on their invitation.

        Raises:
            InvitationNotPendingError: The user already set a password.
        """
        if not user.invitation_pending:
            raise InvitationNotPendingError
        token = await self.users.issue_setup_token(user.id)
        await self.dispatch(
            UserInvited(
                user_id=user.id,
                name=user.name,
                email=user.email,
                token=token,
            ),
        )

    async def invite_user(
        self,
        *,
        name: str,
        email: str,
        role: Role = Role.USER,
    ) -> User:
        """Create a user with ``role`` and invite them to set a password.

        The account gets a random password nobody knows, so it cannot be used
        to sign in until the invitation link sets a real one.

        Args:
            name: Name of the record.
            email: Email address.
            role: Predefined role assigned to the new user.

        Returns:
            The new user.
        """
        user = await self.users.create(
            name=name,
            email=email,
            password=secrets.token_urlsafe(32),
        )
        await self._assign_role(user, role)
        token = await self.users.issue_setup_token(user.id)
        await self.dispatch(
            UserInvited(
                user_id=user.id,
                name=user.name,
                email=user.email,
                token=token,
            ),
        )
        return user

    async def _assign_role(self, user: User, role: Role) -> None:
        """Assign the predefined ``role`` to a newly registered user.

        Args:
            user: Newly registered user.
            role: Predefined role to assign.
        """
        match = next(
            (
                item
                for item in await self.roles.list()
                if item.slug == role.value
            ),
            None,
        )
        if match is None:
            if role is not Role.USER:
                raise RoleNotFoundError
            return
        await self.roles.sync_roles(user.id, [match.id])

    async def login(self, *, email: str, password: str) -> AuthResult:
        """Authenticate a user and return an access token.

        Args:
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            A user and return an access token.
        """
        user = await self.users.authenticate(email=email, password=password)
        await self.dispatch(
            UserAuthenticated(user_id=user.id, email=user.email),
        )
        return self._result(user)

    async def user_from_token(self, token: str) -> User:
        """Resolve the user referenced by ``token``.

        The user row and its token version are read from the repository
        on every call, so revocation and deletion take effect at once.
        Only role and permission data is cached.

        Args:
            token: Bearer token to verify.

        Returns:
            The user referenced by ``token``.
        """
        payload = self.tokens.decode(token)
        try:
            user_id = int(str(payload.get("sub")))
            version = int(str(payload.get("ver", 0)))
        except (TypeError, ValueError) as exc:
            raise InvalidTokenError from exc
        try:
            user = await self.users.get(user_id)
        except UserNotFoundError as exc:
            raise InvalidTokenError from exc
        if version != (user.token_version or 0):
            raise InvalidTokenError
        roles, permissions = await self._access(user_id)
        attach_permissions(user, roles=roles, permissions=permissions)
        return user

    async def _access(self, user_id: int) -> tuple[list[str], list[str]]:
        """Return the role slugs and permission names of ``user_id``.

        Args:
            user_id: Identifier of the user.

        Returns:
            The role slugs and effective permission names.
        """
        cached = await self._cached_access(user_id)
        if cached is not None:
            return cached
        roles = [role.slug for role in await self.roles.list_for_user(user_id)]
        permissions = [
            permission.name
            for permission in await self.permissions.list_for_user(user_id)
        ]
        await self._store_access(user_id, roles, permissions)
        return roles, permissions

    async def _cached_access(
        self,
        user_id: int,
    ) -> tuple[list[str], list[str]] | None:
        """Return the cached role and permission data of ``user_id``.

        Args:
            user_id: Identifier of the user.

        Returns:
            The cached data, or ``None`` on a miss, a malformed payload,
            or an unavailable cache (fail open to the repositories).
        """
        if self.cache is None:
            return None
        result = await attempt(
            self.cache.get(user_cache_key(user_id)),
            catch=Exception,
        )
        match result:
            case Err(error=error):
                logger.warning("user_cache_read_failed", exc_info=error)
                return None
            case Ok(value=str() as raw):
                return self._decode_access(raw)
            case Ok():
                return None

    @staticmethod
    def _decode_access(raw: str) -> tuple[list[str], list[str]] | None:
        """Decode a cached role and permission payload, if well-formed.

        Args:
            raw: Serialized payload read from the cache.

        Returns:
            The role slugs and permission names, or ``None`` when malformed.
        """
        try:
            data = json.loads(raw)
            roles = [str(value) for value in data["roles"]]
            permissions = [str(value) for value in data["permissions"]]
        except (KeyError, TypeError, ValueError) as exc:
            logger.warning("user_cache_malformed", exc_info=exc)
            return None
        return roles, permissions

    async def _store_access(
        self,
        user_id: int,
        roles: list[str],
        permissions: list[str],
    ) -> None:
        """Store the role and permission data of ``user_id`` in the cache.

        Args:
            user_id: Identifier of the user.
            roles: Role slugs of the user.
            permissions: Effective permission names of the user.
        """
        if self.cache is None:
            return
        payload = json.dumps({"roles": roles, "permissions": permissions})
        result = await attempt(
            self.cache.set(
                user_cache_key(user_id),
                payload,
                ttl=self.user_ttl,
            ),
            catch=Exception,
        )
        if isinstance(result, Err):
            logger.warning("user_cache_write_failed", exc_info=result.error)

    async def logout(self, user: User) -> None:
        """End the session for ``user``, revoking its tokens.

        Args:
            user: User record.
        """
        await self.users.revoke_tokens(user.id)
        await self.dispatch(
            UserLoggedOut(user_id=user.id, email=user.email),
        )

    def _result(self, user: User) -> AuthResult:
        """Issue an access token for ``user``."""
        token, expires_in = self.tokens.encode(
            user.id,
            user.token_version or 0,
        )
        return AuthResult(user=user, token=token, expires_in=expires_in)
