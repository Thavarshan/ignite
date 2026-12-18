"""Invite user action.

This module implements the invite user action.
"""

from ignite.app.contracts.authenticator import (
    Authenticator,
)
from ignite.app.enums.role import Role
from ignite.app.models.user import User


class InviteUserAction:
    """Create a user and invite them to set a password.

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
        role: Role = Role.USER,
    ) -> User:
        """Create a user with ``role`` and send the invitation.

        Args:
            name: Name of the record.
            email: Email address.
            role: Predefined role assigned to the new user.

        Returns:
            The new user.
        """
        return await self.auth.invite_user(name=name, email=email, role=role)
