"""Ticket message created event.

This module implements the ticket message created event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class TicketMessageCreated(Event):
    """A customer reply or internal staff note was added to a ticket.

    Attributes:
        ticket_id: Identifier of the ticket.
        message_id: Identifier of the created message.
        user_id: Identifier of the message author.
        is_internal: Whether the message is a staff-only internal note.
    """

    ticket_id: int
    message_id: int
    user_id: int
    recipient_id: int | None = None
    is_internal: bool = False
