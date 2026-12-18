"""Authentication service provider.

This module implements the authentication service provider.
"""

from dishka import Provider, Scope
from fastapi import Request

from ignite.app.auth.guards import resolve_user
from ignite.app.auth.jwt import JwtService
from ignite.app.contracts.authenticator import (
    Authenticator,
)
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
from ignite.app.models.user import User
from ignite.app.services.auth import AuthService
from ignite.app.support.repository import Config


class AuthServiceProvider(Provider):
    """Bind JWT issuance and request authentication.

    The JWT issuance and request authentication is bound.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(JwtService, scope=Scope.APP)
        self.provide(self.token_service, scope=Scope.APP)
        self.provide(self.auth_service, scope=Scope.REQUEST)
        self.provide(self.authenticator, scope=Scope.REQUEST)
        self.provide(self.current_user, scope=Scope.REQUEST)

    def token_service(self, jwt_service: JwtService) -> TokenService:
        """Expose JWT handling through its contract.

        Args:
            jwt_service: Jwt service supplied by the caller.

        Returns:
            JWT handling through its contract.
        """
        return jwt_service

    def auth_service(  # noqa: PLR0913
        self,
        users: UserManager,
        tokens: TokenService,
        events: EventDispatcher,
        *,
        roles: RoleManager,
        permissions: PermissionManager,
        cache: Cache,
        config: Config,
    ) -> AuthService:
        """Build the auth service with the shared cache.

        Args:
            users: User manager service.
            tokens: Token service supplied by the caller.
            events: Event dispatcher.
            roles: Role manager.
            permissions: Permission manager.
            cache: Cache holding user snapshots.
            config: Application configuration.

        Returns:
            The auth service bound to the shared cache.
        """
        return AuthService(
            users,
            tokens,
            events,
            roles=roles,
            permissions=permissions,
            cache=cache,
            user_ttl=config.require_int("cache.user_ttl"),
        )

    def authenticator(self, auth: AuthService) -> Authenticator:
        """Expose the auth service through its contract.

        Args:
            auth: Authentication configuration.

        Returns:
            The auth service through its contract.
        """
        return auth

    async def current_user(
        self,
        request: Request,
        auth: Authenticator,
    ) -> User:
        """Return the user authenticated by the request token.

        Args:
            request: Incoming HTTP request.
            auth: Authentication configuration.

        Returns:
            The user authenticated by the request token.
        """
        return await resolve_user(request, auth)
