"""Ticket status transition collection resource.

The resource exposes only fields safe for this audience.
"""

from pydantic import BaseModel

from ignite.app.http.resources.ticket_status_history import (
    TicketStatusHistoryResource,
)


class TicketStatusHistoryListResource(BaseModel):
    """Status transitions in ticket lifecycle order.

    The resource exposes only fields safe for this audience.
    """

    data: list[TicketStatusHistoryResource]
