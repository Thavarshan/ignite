"""Authorization policy for single-tenant support tickets.

Each check combines permissions with role and ownership rules.
"""

from ignite.app.enums.permission_action import PermissionAction
from ignite.app.enums.resource import Resource
from ignite.app.enums.role import Role
from ignite.app.models.ticket import Ticket
from ignite.app.models.user import User
from ignite.app.policies.access import (
    allows_action,
    is_admin,
    role_slugs,
)


class TicketPolicy:
    """Authorize requester access and staff queue operations.

    Each check combines permissions with role and ownership rules.
    """

    def view_any(self, user: User) -> bool:
        """Require the ticket read permission before listing.

        Each check combines permissions with role and ownership rules.
        """
        return allows_action(user, Resource.TICKETS, PermissionAction.READ)

    def view(self, user: User, record: object) -> bool:
        """Allow requesters their own tickets and agents their queue.

        Each check combines permissions with role and ownership rules.
        """
        if not isinstance(record, Ticket):
            return False
        if is_admin(user):
            return True
        if record.requester_id == user.id:
            return allows_action(user, Resource.TICKETS, PermissionAction.READ)
        return self.is_staff(user) and (
            allows_action(user, Resource.TICKETS, PermissionAction.ASSIGN)
            or record.assigned_to_id in (None, user.id)
        )

    def create(self, user: User) -> bool:
        """Require permission to create a support ticket.

        Each check combines permissions with role and ownership rules.
        """
        return allows_action(user, Resource.TICKETS, PermissionAction.CREATE)

    def update(self, user: User, record: Ticket) -> bool:
        """Allow staff to update tickets visible in their queue.

        Each check combines permissions with role and ownership rules.
        """
        return is_admin(user) or (
            self.is_staff(user)
            and allows_action(user, Resource.TICKETS, PermissionAction.UPDATE)
            and self.view(user, record)
        )

    def assign(
        self,
        user: User,
        record: Ticket,
        assignee_id: int | None,
    ) -> bool:
        """Allow self-claiming; require permission to assign other agents.

        Each check combines permissions with role and ownership rules.
        """
        if is_admin(user):
            return True
        if not self.is_staff(user) or not self.view(user, record):
            return False
        if allows_action(user, Resource.TICKETS, PermissionAction.ASSIGN):
            return True
        return assignee_id == user.id and record.assigned_to_id is None

    def reply(self, user: User, record: Ticket) -> bool:
        """Allow requesters and staff to add customer-visible messages.

        Each check combines permissions with role and ownership rules.
        """
        if not self.view(user, record):
            return False
        if is_admin(user) or self.is_staff(user):
            return allows_action(
                user,
                Resource.TICKETS,
                PermissionAction.UPDATE,
            )
        return allows_action(user, Resource.TICKETS, PermissionAction.CREATE)

    def view_notes(self, user: User, record: Ticket) -> bool:
        """Allow only authorized staff to read private ticket notes.

        Each check combines permissions with role and ownership rules.
        """
        return self.view(user, record) and (
            is_admin(user)
            or (
                self.is_staff(user)
                and allows_action(
                    user,
                    Resource.TICKET_NOTES,
                    PermissionAction.READ,
                )
            )
        )

    def create_note(self, user: User, record: Ticket) -> bool:
        """Allow only authorized staff to add private ticket notes.

        Each check combines permissions with role and ownership rules.
        """
        return self.view(user, record) and (
            is_admin(user)
            or (
                self.is_staff(user)
                and allows_action(
                    user,
                    Resource.TICKET_NOTES,
                    PermissionAction.CREATE,
                )
            )
        )

    def can_list_all(self, user: User) -> bool:
        """Return whether the viewer may browse the complete ticket queue.

        Each check combines permissions with role and ownership rules.
        """
        return is_admin(user) or (
            self.is_staff(user)
            and allows_action(user, Resource.TICKETS, PermissionAction.ASSIGN)
        )

    def is_staff(self, user: User) -> bool:
        """Return whether the viewer has the agent role and read permission.

        Each check combines permissions with role and ownership rules.
        """
        return Role.AGENT.value in role_slugs(user) and allows_action(
            user,
            Resource.TICKETS,
            PermissionAction.READ,
        )
