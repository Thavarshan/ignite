"""Ticket conversation message request.

Pydantic validates the supplied values and rejects unknown fields.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class StoreTicketMessageRequest(BaseRequest):
    """Body and visibility requested for a conversation entry.

    Pydantic validates the supplied values and rejects unknown fields.
    """

    body: str = Field(min_length=1, max_length=10000)
    is_internal: bool = False
