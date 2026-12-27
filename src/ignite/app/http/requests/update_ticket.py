"""Support ticket update request.

Pydantic validates the supplied values and rejects unknown fields.
"""

from pydantic import Field

from ignite.app.enums.ticket_priority import TicketPriority
from ignite.app.enums.ticket_status import TicketStatus
from ignite.app.http.requests.base import BaseRequest


class UpdateTicketRequest(BaseRequest):
    """Optional lifecycle and operational updates for a ticket.

    Pydantic validates the supplied values and rejects unknown fields.
    """

    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    category: str | None = Field(default=None, max_length=100)
    team: str | None = Field(default=None, max_length=100)
    assigned_to_id: int | None = None
    reason: str | None = Field(default=None, max_length=1000)
