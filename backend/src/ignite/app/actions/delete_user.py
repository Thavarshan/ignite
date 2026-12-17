"""Delete user action.

This module implements the delete user action.
"""

from ignite.app.contracts.user_manager import (
    UserManager,
)


class DeleteUserAction:
    """Delete a user by identifier.

    Attributes:
        users: User manager.
    """

    def __init__(self, users: UserManager) -> None:
        """Store the user manager.

        Args:
            users: User manager.
        """
        self.users: UserManager = users

    async def execute(self, user_id: int) -> None:
        """Delete the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
        """
        await self.users.delete(user_id)
