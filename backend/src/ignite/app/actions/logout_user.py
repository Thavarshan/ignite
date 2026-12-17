"""Logout user action.

This module implements the logout user action.
"""

from ignite.app.contracts.authenticator import Authenticator
from ignite.app.models.user import User


class LogoutUserAction:
    """End a user's session from values supplied by any delivery layer.

    Attributes:
        auth: Authentication configuration.
    """

    def __init__(self, auth: Authenticator) -> None:
        """Store the authenticator.

        Args:
            auth: Authentication configuration.
        """
        self.auth: Authenticator = auth

    async def execute(self, *, user: User) -> None:
        """Revoke every token issued to ``user``.

        Args:
            user: Authenticated user whose tokens are revoked.
        """
        await self.auth.logout(user)
