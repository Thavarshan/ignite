"""Authentication controller.

This module implements the authentication controller.
"""

from dishka import FromDishka
from fastapi import Request

from ignite.app.actions.login import LoginUserAction
from ignite.app.actions.logout_user import LogoutUserAction
from ignite.app.actions.register_user import RegisterUserAction
from ignite.app.auth.guards import resolve_user
from ignite.app.contracts.authenticator import (
    Authenticator,
)
from ignite.app.enums.role import Role
from ignite.app.exceptions import (
    AuthenticationError,
    ForbiddenError,
    RegistrationClosedError,
)
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.login_user import LoginUserRequest
from ignite.app.http.requests.store_user import StoreUserRequest
from ignite.app.http.resources.auth import AuthResource
from ignite.app.http.resources.user import UserResource
from ignite.app.models.user import User
from ignite.app.policies.access import is_admin
from ignite.app.support.repository import Config


def registration_open(config: Config) -> bool:
    """Return whether anonymous sign-up is allowed.

    Args:
        config: Application configuration.

    Returns:
        ``True`` when ``auth.registration`` is ``open``, or unset in a local
        environment.
    """
    setting = str(config.get("auth.registration", "") or "").strip().lower()
    if not setting:
        return bool(config.get("app.env") == "local")
    return bool(setting == "open")


class AuthController(Controller):
    """Handle registration and authentication requests.

    The registration and authentication requests is handled.
    """

    async def register(
        self,
        request: StoreUserRequest,
        http_request: Request,
        action: FromDishka[RegisterUserAction],
        auth: FromDishka[Authenticator],
        config: FromDishka[Config],
    ) -> AuthResource:
        """Register a user and return an access token.

        Elevated roles (agent, admin) may only be assigned by an
        authenticated administrator; public registration always
        assigns the default user role.

        Args:
            request: Incoming HTTP request.
            http_request: Raw HTTP request for optional credentials.
            action: Action to perform.
            auth: Authentication configuration.
            config: Application configuration.

        Returns:
            A user and return an access token.

        Raises:
            ForbiddenError: When a role above user is requested by a
                non-administrator.
            RegistrationClosedError: When sign-up is closed and the caller is
                not an administrator.
        """
        actor = await self._optional_user(http_request, auth)
        is_administrator = actor is not None and is_admin(actor)
        if not registration_open(config) and not is_administrator:
            raise RegistrationClosedError
        if request.role is not Role.USER and not is_administrator:
            raise ForbiddenError
        return AuthResource.from_result(
            await action.execute(
                name=request.name,
                email=request.email,
                password=request.password,
                role=request.role,
            ),
        )

    @staticmethod
    async def _optional_user(
        request: Request,
        auth: Authenticator,
    ) -> User | None:
        """Return the authenticated user for ``request``, if any.

        Args:
            request: Raw HTTP request.
            auth: Authentication configuration.

        Returns:
            The authenticated user, or ``None`` when anonymous.
        """
        try:
            return await resolve_user(request, auth)
        except AuthenticationError:
            return None

    async def login(
        self,
        request: LoginUserRequest,
        action: FromDishka[LoginUserAction],
    ) -> AuthResource:
        """Authenticate a user and return an access token.

        Args:
            request: Incoming HTTP request.
            action: Action to perform.

        Returns:
            A user and return an access token.
        """
        return AuthResource.from_result(
            await action.execute(
                email=request.email,
                password=request.password,
            ),
        )

    async def me(self, user: FromDishka[User]) -> UserResource:
        """Return the authenticated user.

        Args:
            user: User record.

        Returns:
            The authenticated user.
        """
        return UserResource.model_validate(user)

    async def logout(
        self,
        user: FromDishka[User],
        action: FromDishka[LogoutUserAction],
    ) -> None:
        """End the authenticated session.

        Args:
            user: User record.
            action: Action to perform.
        """
        await action.execute(user=user)
