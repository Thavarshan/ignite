"""Support ticket priority levels.

These values are persisted and exposed by the ticket API.
"""

from enum import StrEnum


class TicketPriority(StrEnum):
    """A supported ticket priority.

    These values are persisted and exposed by the ticket API.
    """

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"
