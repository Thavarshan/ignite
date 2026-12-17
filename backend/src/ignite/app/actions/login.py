"""Login user action.

This module implements the login user action.
"""

from ignite.app.auth.result import AuthResult
from ignite.app.contracts.authenticator import (
    Authenticator,
)


class LoginUserAction:
    """Authenticate a user from credentials supplied by any delivery layer.

    Attributes:
        auth: Authentication configuration.
    """

    def __init__(self, auth: Authenticator) -> None:
        """Store the authenticator.

        Args:
            auth: Authentication configuration.
        """
        self.auth: Authenticator = auth

    async def execute(self, *, email: str, password: str) -> AuthResult:
        """Authenticate and return the user with an access token.

        Args:
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            The user with an access token.
        """
        return await self.auth.login(email=email, password=password)
