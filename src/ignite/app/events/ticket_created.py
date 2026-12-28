"""Ticket created event.

This event records that a user opened a support ticket without carrying
conversation content.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class TicketCreated(Event):
    """A support ticket was opened.

    Attributes:
        ticket_id: Identifier of the created ticket.
        title: Ticket title.
        user_id: Identifier of the user who opened the ticket.
    """

    ticket_id: int
    title: str
    user_id: int
