"""Complete password setup action.

This module implements the complete password setup action.
"""

from ignite.app.contracts.user_manager import UserManager


class CompletePasswordSetupAction:
    """Set the password for an invitation link and use the link up.

    Attributes:
        users: User manager.
    """

    def __init__(self, users: UserManager) -> None:
        """Store the user manager.

        Args:
            users: User manager.
        """
        self.users: UserManager = users

    async def execute(self, *, token: str, password: str) -> None:
        """Set the password of the user holding ``token``.

        Args:
            token: Raw setup token from the invitation link.
            password: New password chosen by the user.
        """
        await self.users.complete_setup(token=token, password=password)
