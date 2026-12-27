"""Support ticket list filters.

Pydantic validates the supplied values and rejects unknown fields.
"""

from pydantic import Field

from ignite.app.enums.ticket_priority import TicketPriority
from ignite.app.enums.ticket_status import TicketStatus
from ignite.app.http.requests.paginate import PaginateRequest


class TicketFiltersRequest(PaginateRequest):
    """Validated paging, lifecycle, priority, and text-search parameters.

    Pydantic validates the supplied values and rejects unknown fields.
    """

    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    search: str | None = Field(default=None, max_length=100)
