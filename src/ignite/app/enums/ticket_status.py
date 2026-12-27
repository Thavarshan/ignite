"""Support ticket lifecycle statuses.

These values are persisted and exposed by the ticket API.
"""

from enum import StrEnum


class TicketStatus(StrEnum):
    """A supported state in a ticket's lifecycle.

    These values are persisted and exposed by the ticket API.
    """

    OPEN = "open"
    PENDING = "pending"
    RESOLVED = "resolved"
    CLOSED = "closed"
