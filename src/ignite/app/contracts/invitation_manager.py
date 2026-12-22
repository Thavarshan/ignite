"""Invitation manager contract.

This module implements the invitation manager contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

from ignite.app.enums.role import Role

if TYPE_CHECKING:
    from ignite.app.models.user import User


@runtime_checkable
class InvitationManager(Protocol):
    """Create invited users and send their invitations.

    Implementations of this protocol provide these operations.
    """

    async def invite_user(
        self,
        *,
        name: str,
        email: str,
        role: Role = Role.USER,
        actor_user_id: int | None = None,
    ) -> User:
        """Create a user with ``role`` and send an invitation to set a password.

        Args:
            name: Name of the record.
            email: Email address.
            role: Predefined role assigned to the new user.
            actor_user_id: Identifier of the user creating the invitation.

        Returns:
            The new user.
        """
        ...

    async def resend_invitation(
        self,
        user: User,
        *,
        actor_user_id: int | None = None,
    ) -> None:
        """Queue a new invitation email for a user who has not set a password.

        Args:
            user: User still waiting on their invitation.
            actor_user_id: Identifier of the user resending it.
        """
        ...
