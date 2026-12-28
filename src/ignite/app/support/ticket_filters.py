"""Typed application inputs for support ticket queries and updates.

These immutable values carry validated inputs across layers.
"""

from dataclasses import dataclass

from ignite.app.enums.ticket_priority import TicketPriority
from ignite.app.enums.ticket_status import TicketStatus
from ignite.app.pagination.page import Page


@dataclass(frozen=True, kw_only=True)
class TicketFilters:
    """Visibility and search criteria for a ticket list.

    These immutable values carry validated inputs across layers.
    """

    viewer_id: int
    staff: bool
    all_tickets: bool
    page: Page
    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    search: str | None = None


@dataclass(frozen=True, kw_only=True)
class TicketChanges:
    """Validated values to apply to a ticket with an actor.

    These immutable values carry validated inputs across layers.
    """

    actor_id: int
    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    category: str | None = None
    team: str | None = None
    assigned_to_id: int | None = None
    change_assignee: bool = False
    reason: str | None = None
