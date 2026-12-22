"""Complete password reset action.

This module implements the operation that consumes a reset token.
"""

from ignite.app.contracts.user_manager import UserManager


class CompletePasswordResetAction:
    """Set a new password using a single-use reset token.

    The action delegates reset-token validation and password persistence to
    the user manager.
    """

    def __init__(self, users: UserManager) -> None:
        """Store the user manager dependency.

        Args:
            users: Manager that validates and consumes password reset tokens.
        """
        self.users = users

    async def execute(self, *, token: str, password: str) -> None:
        """Consume ``token`` and update the user's password.

        Args:
            token: Raw reset token from the email link.
            password: New password selected by the user.
        """
        await self.users.complete_password_reset(
            token=token,
            password=password,
        )
