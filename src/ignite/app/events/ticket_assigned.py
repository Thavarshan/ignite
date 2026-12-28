"""Ticket assigned event.

This module implements the ticket assigned event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class TicketAssigned(Event):
    """A support ticket was assigned to an agent or unassigned.

    Attributes:
        ticket_id: Identifier of the ticket.
        user_id: Identifier of the requester/owner of the ticket.
        assigned_to_id: Identifier of the agent receiving the ticket, if any.
    """

    ticket_id: int
    user_id: int
    assigned_to_id: int | None = None
