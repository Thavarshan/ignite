"""Authorization policy for single-tenant support tickets.

Each check combines permissions with role and ownership rules.
"""

from ignite.app.enums.role import Role
from ignite.app.models.ticket import Ticket
from ignite.app.models.user import User
from ignite.app.policies.access import (
    has_permission,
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
        return has_permission(user, "tickets:read")

    def view(self, user: User, record: object) -> bool:
        """Allow requesters their own tickets and agents their queue.

        Each check combines permissions with role and ownership rules.
        """
        if not isinstance(record, Ticket):
            return False
        if is_admin(user):
            return True
        if record.requester_id == user.id:
            return has_permission(user, "tickets:read")
        return self.is_staff(user) and (
            has_permission(user, "tickets:assign")
            or record.assigned_to_id in (None, user.id)
        )

    def create(self, user: User) -> bool:
        """Require permission to create a support ticket.

        Each check combines permissions with role and ownership rules.
        """
        return has_permission(user, "tickets:create")

    def update(self, user: User, record: Ticket) -> bool:
        """Allow staff to update tickets visible in their queue.

        Each check combines permissions with role and ownership rules.
        """
        return is_admin(user) or (
            self.is_staff(user)
            and has_permission(user, "tickets:update")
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
        if has_permission(user, "tickets:assign"):
            return True
        return assignee_id in (None, user.id) and record.assigned_to_id in (
            None,
            user.id,
        )

    def reply(self, user: User, record: Ticket) -> bool:
        """Allow requesters and staff to add customer-visible messages.

        Each check combines permissions with role and ownership rules.
        """
        if not self.view(user, record):
            return False
        if is_admin(user) or self.is_staff(user):
            return has_permission(user, "tickets:update")
        return has_permission(user, "tickets:create")

    def view_notes(self, user: User, record: Ticket) -> bool:
        """Allow only authorized staff to read private ticket notes.

        Each check combines permissions with role and ownership rules.
        """
        return self.view(user, record) and (
            is_admin(user)
            or (
                self.is_staff(user)
                and has_permission(user, "ticket_notes:read")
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
                and has_permission(user, "ticket_notes:create")
            )
        )

    def can_list_all(self, user: User) -> bool:
        """Return whether the viewer may browse the complete ticket queue.

        Each check combines permissions with role and ownership rules.
        """
        return is_admin(user) or (
            self.is_staff(user) and has_permission(user, "tickets:assign")
        )

    def is_staff(self, user: User) -> bool:
        """Return whether the viewer has the agent role and read permission.

        Each check combines permissions with role and ownership rules.
        """
        return Role.AGENT.value in role_slugs(user) and has_permission(
            user, "tickets:read"
        )
