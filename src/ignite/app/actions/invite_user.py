"""Invite user action.

This module implements the invite user action.
"""

from ignite.app.contracts.invitation_manager import InvitationManager
from ignite.app.enums.role import Role
from ignite.app.models.user import User


class InviteUserAction:
    """Create a user and invite them to set a password.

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
        *,
        name: str,
        email: str,
        role: Role = Role.USER,
        actor_user_id: int | None = None,
    ) -> User:
        """Create a user with ``role`` and send the invitation.

        Args:
            name: Name of the record.
            email: Email address.
            role: Predefined role assigned to the new user.
            actor_user_id: Identifier of the inviting user.

        Returns:
            The new user.
        """
        return await self.invitations.invite_user(
            name=name,
            email=email,
            role=role,
            actor_user_id=actor_user_id,
        )
