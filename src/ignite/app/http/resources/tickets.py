"""Paginated ticket collection resource.

The resource exposes only fields safe for this audience.
"""

from pydantic import BaseModel

from ignite.app.http.resources.ticket import TicketResource


class TicketsResource(BaseModel):
    """A page of tickets visible to the authenticated user.

    The resource exposes only fields safe for this audience.
    """

    data: list[TicketResource]
