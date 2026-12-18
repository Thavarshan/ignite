"""Create user action.

This module implements the create user action.
"""

from ignite.app.contracts.authenticator import (
    Authenticator,
)
from ignite.app.enums.role import Role
from ignite.app.models.user import User


class CreateUserAction:
    """Create a user without signing them in.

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
    ) -> User:
        """Create a user with ``role`` and return the new record.

        Args:
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.
            role: Predefined role assigned to the new user.

        Returns:
            The new user.
        """
        return await self.auth.create_user(
            name=name,
            email=email,
            password=password,
            role=role,
        )
