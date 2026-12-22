"""Resend invitation action.

This module implements the resend invitation action.
"""

from ignite.app.contracts.invitation_manager import InvitationManager
from ignite.app.models.user import User


class ResendInvitationAction:
    """Send a fresh invitation to a user who has not set a password.

    Attributes:
        invitations: Invitation manager.
    """

    def __init__(self, invitations: InvitationManager) -> None:
        """Store the invitation manager.

        Args:
            invitations: Invitation manager.
        """
        self.invitations: InvitationManager = invitations

    async def execute(
        self,
        user: User,
        *,
        actor_user_id: int | None = None,
    ) -> None:
        """Issue a new invitation link for ``user``.

        Args:
            user: User still waiting on their invitation.
            actor_user_id: Identifier of the user resending it.
        """
        await self.invitations.resend_invitation(
            user,
            actor_user_id=actor_user_id,
        )
