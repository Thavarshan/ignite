"""Paginated ticket conversation resource.

The resource exposes only fields safe for this audience.
"""

from pydantic import BaseModel

from ignite.app.http.resources.ticket_message import TicketMessageResource


class TicketMessagesResource(BaseModel):
    """Messages visible to the requesting customer or support agent.

    The resource exposes only fields safe for this audience.
    """

    data: list[TicketMessageResource]
