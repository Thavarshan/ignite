"""Register user action.

This module implements the register user action.
"""

from ignite.app.auth.result import AuthResult
from ignite.app.contracts.authenticator import (
    Authenticator,
)
from ignite.app.enums.role import Role


class RegisterUserAction:
    """Register a user from values supplied by any delivery layer.

    Attributes:
        auth: Authentication configuration.
    """

    def __init__(self, auth: Authenticator) -> None:
        """Store the authenticator.

        Args:
            auth: Authentication configuration.
        """
        self.auth: Authenticator = auth

    async def execute(
        self,
        *,
        name: str,
        email: str,
        password: str,
        role: Role = Role.USER,
    ) -> AuthResult:
        """Register and return the new user with an access token.

        Args:
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.
            role: Predefined role assigned to the new user.

        Returns:
            The new user with an access token.
        """
        return await self.auth.register(
            name=name,
            email=email,
            password=password,
            role=role,
        )
