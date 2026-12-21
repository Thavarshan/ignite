"""Update user action.

This module implements the update user action.
"""

from ignite.app.contracts.user_manager import (
    UserManager,
)
from ignite.app.models.user import User


class UpdateUserAction:
    """Update a user from values supplied by any delivery layer.

    Attributes:
        users: User manager.
    """

    def __init__(self, users: UserManager) -> None:
        """Store the user manager.

        Args:
            users: User manager.
        """
        self.users: UserManager = users

    async def execute(
        self,
        user_id: int,
        *,
        name: str | None = None,
        email: str | None = None,
        password: str | None = None,
    ) -> User:
        """Update and return the user.

        Args:
            user_id: Identifier of the user.
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            The user.
        """
        return await self.users.update(
            user_id,
            name=name,
            email=email,
            password=password,
        )
