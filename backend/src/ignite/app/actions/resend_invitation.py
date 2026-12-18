"""Resend invitation action.

This module implements the resend invitation action.
"""

from ignite.app.contracts.authenticator import (
    Authenticator,
)
from ignite.app.models.user import User


class ResendInvitationAction:
    """Send a fresh invitation to a user who has not set a password.

    Attributes:
        auth: Authentication configuration.
    """

    def __init__(self, auth: Authenticator) -> None:
        """Store the authenticator.

        Args:
            auth: Authentication configuration.
        """
        self.auth: Authenticator = auth

    async def execute(self, user: User) -> None:
        """Issue a new invitation link for ``user``.

        Args:
            user: User still waiting on their invitation.
        """
        await self.auth.resend_invitation(user)
