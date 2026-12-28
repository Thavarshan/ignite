"""Business logic for support tickets and private conversations.

Lifecycle and persistence rules stay within the ticket service.
"""

from collections.abc import Sequence
from datetime import UTC, datetime

from ignite.app.concerns import DispatchesEvents
from ignite.app.contracts.event_dispatcher import EventDispatcher
from ignite.app.contracts.role_repository import RoleRepository
from ignite.app.contracts.ticket_manager import TicketManager
from ignite.app.contracts.ticket_repository import TicketRepository
from ignite.app.enums.role import Role
from ignite.app.enums.ticket_priority import TicketPriority
from ignite.app.enums.ticket_status import TicketStatus
from ignite.app.events import (
    TicketAssigned,
    TicketCreated,
    TicketMessageCreated,
    TicketUpdated,
)
from ignite.app.exceptions import (
    InvalidTicketAssigneeError,
    InvalidTicketTransitionError,
    TicketNotFoundError,
)
from ignite.app.models.ticket import Ticket
from ignite.app.models.ticket_conversation import TicketConversation
from ignite.app.models.ticket_message import TicketMessage
from ignite.app.models.ticket_status_history import TicketStatusHistory
from ignite.app.support.lookup import require_found
from ignite.app.support.ticket_filters import TicketChanges, TicketFilters

_ALLOWED_TRANSITIONS: dict[TicketStatus, frozenset[TicketStatus]] = {
    TicketStatus.OPEN: frozenset(
        {TicketStatus.PENDING, TicketStatus.RESOLVED, TicketStatus.CLOSED},
    ),
    TicketStatus.PENDING: frozenset(
        {TicketStatus.OPEN, TicketStatus.RESOLVED, TicketStatus.CLOSED},
    ),
    TicketStatus.RESOLVED: frozenset(
        {TicketStatus.OPEN, TicketStatus.CLOSED},
    ),
    TicketStatus.CLOSED: frozenset({TicketStatus.OPEN}),
}


class TicketService(DispatchesEvents, TicketManager):
    """Coordinate ticket persistence and lifecycle rules.

    Lifecycle and persistence rules stay within the ticket service.

    Attributes:
        tickets: Ticket repository.
        roles: Role repository.
        events: Event dispatcher.
    """

    def __init__(
        self,
        tickets: TicketRepository,
        roles: RoleRepository,
        events: EventDispatcher,
    ) -> None:
        """Store the ticket and role repositories.

        Lifecycle and persistence rules stay within the ticket service.

        Args:
            tickets: Ticket repository.
            roles: Role repository.
            events: Event dispatcher.
        """
        self.tickets = tickets
        self.roles = roles
        self.events = events

    async def list(self, filters: TicketFilters) -> Sequence[Ticket]:
        """Return the page of tickets visible to ``viewer_id``.

        Lifecycle and persistence rules stay within the ticket service.
        """
        return await self.tickets.list(filters)

    async def get(
        self,
        ticket_id: int,
        *,
        for_update: bool = False,
    ) -> Ticket:
        """Return a ticket or raise a safe not-found error.

        Lifecycle and persistence rules stay within the ticket service.
        """
        return require_found(
            await self.tickets.find(ticket_id, for_update=for_update),
            lambda: TicketNotFoundError(ticket_id),
        )

    async def create(
        self,
        *,
        requester_id: int,
        title: str,
        body: str,
        category: str | None = None,
    ) -> Ticket:
        """Create a ticket, its conversation, opening message, and history.

        Lifecycle and persistence rules stay within the ticket service.
        """
        ticket = Ticket(
            requester_id=requester_id,
            title=title,
            category=category,
            source="portal",
            status=TicketStatus.OPEN.value,
            priority=TicketPriority.NORMAL.value,
            conversation=TicketConversation(
                messages=[
                    TicketMessage(
                        author_id=requester_id,
                        body=body,
                        is_internal=False,
                    ),
                ],
            ),
            status_history=[
                TicketStatusHistory(
                    actor_id=requester_id,
                    from_status=None,
                    to_status=TicketStatus.OPEN.value,
                    reason="Ticket created",
                ),
            ],
        )
        created = await self.tickets.add(ticket)
        await self.dispatch(
            TicketCreated(
                ticket_id=created.id,
                title=created.title,
                user_id=requester_id,
                actor_user_id=requester_id,
            ),
        )
        return await self.get(created.id)

    async def update(
        self,
        ticket_id: int,
        changes: TicketChanges,
    ) -> Ticket:
        """Apply allowed lifecycle, priority, team, and assignment changes.

        Lifecycle and persistence rules stay within the ticket service.
        """
        ticket = await self.get(ticket_id, for_update=True)
        old_status = ticket.status
        old_priority = ticket.priority
        old_team = ticket.team
        old_category = ticket.category
        old_assignee = ticket.assigned_to_id

        self._apply_status_change(ticket, changes)
        if changes.priority is not None:
            ticket.priority = changes.priority.value
        if changes.category is not None:
            ticket.category = changes.category
        if changes.team is not None:
            ticket.team = changes.team
        if changes.change_assignee:
            await self._validate_assignee(changes.assigned_to_id)
            ticket.assigned_to_id = changes.assigned_to_id
        ticket.updated_at = datetime.now(UTC)
        saved = await self.tickets.save(ticket)
        await self._dispatch_update_events(
            saved,
            changes,
            status_changed=saved.status != old_status,
            priority_changed=saved.priority != old_priority,
            team_changed=saved.team != old_team,
            category_changed=saved.category != old_category,
            assignee_changed=(
                changes.change_assignee and saved.assigned_to_id != old_assignee
            ),
        )
        return saved

    def _apply_status_change(
        self,
        ticket: Ticket,
        changes: TicketChanges,
    ) -> None:
        """Apply and record status transitions if changed."""
        if changes.status is None or changes.status.value == ticket.status:
            return
        self._validate_transition(ticket.status, changes.status)
        old_status = ticket.status
        ticket.status = changes.status.value
        self._set_status_timestamps(ticket, changes.status)
        ticket.status_history.append(
            TicketStatusHistory(
                actor_id=changes.actor_id,
                from_status=old_status,
                to_status=changes.status.value,
                reason=changes.reason,
            ),
        )

    async def _dispatch_update_events(  # noqa: PLR0913
        self,
        saved: Ticket,
        changes: TicketChanges,
        *,
        status_changed: bool,
        priority_changed: bool,
        team_changed: bool,
        category_changed: bool,
        assignee_changed: bool,
    ) -> None:
        """Dispatch lifecycle events only for actually modified fields."""
        if assignee_changed:
            await self.dispatch(
                TicketAssigned(
                    ticket_id=saved.id,
                    user_id=saved.requester_id,
                    assigned_to_id=saved.assigned_to_id,
                    actor_user_id=changes.actor_id,
                ),
            )
        if (
            status_changed
            or priority_changed
            or team_changed
            or category_changed
        ):
            await self.dispatch(
                TicketUpdated(
                    ticket_id=saved.id,
                    user_id=saved.requester_id,
                    status=saved.status if status_changed else None,
                    priority=saved.priority if priority_changed else None,
                    team=saved.team if team_changed else None,
                    category=saved.category if category_changed else None,
                    actor_user_id=changes.actor_id,
                ),
            )

    async def messages(
        self,
        ticket_id: int,
        *,
        include_internal: bool,
    ) -> Sequence[TicketMessage]:
        """List conversation messages with private notes explicitly gated.

        Lifecycle and persistence rules stay within the ticket service.
        """
        await self.get(ticket_id)
        return await self.tickets.messages(
            ticket_id,
            include_internal=include_internal,
        )

    async def add_message(
        self,
        ticket_id: int,
        *,
        author_id: int,
        body: str,
        is_internal: bool,
    ) -> TicketMessage:
        """Add a public response or an explicitly private staff note.

        Lifecycle and persistence rules stay within the ticket service.
        """
        ticket = await self.get(ticket_id, for_update=True)
        ticket.updated_at = datetime.now(UTC)
        await self.tickets.save(ticket)
        message = await self.tickets.add_message(
            TicketMessage(
                conversation_id=ticket.conversation.id,
                author_id=author_id,
                body=body,
                is_internal=is_internal,
            ),
        )
        recipient_id = (
            ticket.assigned_to_id
            if author_id == ticket.requester_id
            else ticket.requester_id
        )
        await self.dispatch(
            TicketMessageCreated(
                ticket_id=ticket.id,
                message_id=message.id,
                user_id=author_id,
                recipient_id=recipient_id if not is_internal else None,
                is_internal=is_internal,
                actor_user_id=author_id,
            ),
        )
        return message

    async def status_history(
        self,
        ticket_id: int,
    ) -> Sequence[TicketStatusHistory]:
        """Return the visible ticket's transition history.

        Lifecycle and persistence rules stay within the ticket service.
        """
        await self.get(ticket_id)
        return await self.tickets.status_history(ticket_id)

    @staticmethod
    def _validate_transition(
        current: str,
        requested: TicketStatus,
    ) -> None:
        """Reject unsupported state transitions.

        Lifecycle and persistence rules stay within the ticket service.
        """
        try:
            current_status = TicketStatus(current)
        except ValueError:
            raise InvalidTicketTransitionError(
                current,
                requested.value,
            ) from None
        if requested not in _ALLOWED_TRANSITIONS[current_status]:
            raise InvalidTicketTransitionError(current, requested.value)

    @staticmethod
    def _set_status_timestamps(ticket: Ticket, status: TicketStatus) -> None:
        """Align resolution and closure timestamps with ticket state.

        Lifecycle and persistence rules stay within the ticket service.
        """
        now = datetime.now(UTC)
        if status is TicketStatus.RESOLVED:
            ticket.resolved_at = now
            ticket.closed_at = None
        elif status is TicketStatus.CLOSED:
            ticket.resolved_at = ticket.resolved_at or now
            ticket.closed_at = now
        else:
            ticket.resolved_at = None
            ticket.closed_at = None

    async def _validate_assignee(self, user_id: int | None) -> None:
        """Allow clearing assignment or assigning to staff accounts.

        Lifecycle and persistence rules stay within the ticket service.
        """
        if user_id is None:
            return
        roles = await self.roles.for_user(user_id)
        if not {Role.AGENT.value, Role.ADMIN.value}.intersection(
            role.slug for role in roles
        ):
            raise InvalidTicketAssigneeError
