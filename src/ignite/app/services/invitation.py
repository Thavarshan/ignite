"""Invitation service.

This module implements the invitation service.
"""

import secrets

from ignite.app.concerns import DispatchesEvents
from ignite.app.contracts.event_dispatcher import (
    EventDispatcher,
)
from ignite.app.contracts.invitation_manager import InvitationManager
from ignite.app.contracts.role_manager import (
    RoleManager,
)
from ignite.app.contracts.user_manager import (
    UserManager,
)
from ignite.app.enums.role import Role
from ignite.app.events import UserInvited
from ignite.app.exceptions import InvitationNotPendingError
from ignite.app.models.user import User
from ignite.app.support.predefined_role import assign_predefined_role


class InvitationService(DispatchesEvents, InvitationManager):
    """Invite users to set their own password.

    Attributes:
        users: User manager that creates accounts.
        roles: Role manager that assigns predefined roles.
        events: Event dispatcher.
    """

    def __init__(
        self,
        users: UserManager,
        roles: RoleManager,
        events: EventDispatcher,
    ) -> None:
        """Store the user manager, role manager and dispatcher.

        Args:
            users: User manager that creates accounts.
            roles: Role manager that assigns predefined roles.
            events: Event dispatcher.
        """
        self.users: UserManager = users
        self.roles: RoleManager = roles
        self.events: EventDispatcher = events

    async def invite_user(
        self,
        *,
        name: str,
        email: str,
        role: Role = Role.USER,
        actor_user_id: int | None = None,
    ) -> User:
        """Create a user with ``role`` and invite them to set a password.

        The account gets a random password nobody knows, so it cannot be used
        to sign in until the invitation link sets a real one.

        Args:
            name: Name of the record.
            email: Email address.
            role: Predefined role assigned to the new user.
            actor_user_id: Identifier of the user making the invitation.

        Returns:
            The new user.
        """
        user = await self.users.create(
            name=name,
            email=email,
            password=secrets.token_urlsafe(32),
            invitation_pending=True,
        )
        await assign_predefined_role(
            self.roles,
            user.id,
            role,
            actor_user_id=actor_user_id,
        )
        await self._send(user, actor_user_id=actor_user_id)
        return user

    async def resend_invitation(
        self,
        user: User,
        *,
        actor_user_id: int | None = None,
    ) -> None:
        """Queue a new invitation email, which replaces the previous link.

        Args:
            user: User still waiting on their invitation.
            actor_user_id: Identifier of the user resending it.

        Raises:
            InvitationNotPendingError: The user already set a password.
        """
        if not user.invitation_pending:
            raise InvitationNotPendingError
        await self._send(user, actor_user_id=actor_user_id)

    async def _send(
        self,
        user: User,
        *,
        actor_user_id: int | None = None,
    ) -> None:
        """Dispatch the event that asks for an invitation email.

        Args:
            user: User to invite.
            actor_user_id: Identifier of the user making the invitation.
        """
        await self.dispatch(
            UserInvited(
                user_id=user.id,
                name=user.name,
                email=user.email,
                actor_user_id=actor_user_id,
            ),
        )
