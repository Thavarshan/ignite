"""Ticket updated event.

This module implements the ticket updated event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class TicketUpdated(Event):
    """A support ticket was updated.

    Attributes:
        ticket_id: Identifier of the ticket.
        user_id: Identifier of the requester/owner of the ticket.
        status: Updated status value, if changed.
        priority: Updated priority value, if changed.
    """

    ticket_id: int
    user_id: int
    status: str | None = None
    priority: str | None = None
    category: str | None = None
    team: str | None = None
