"""Support ticket creation request.

Pydantic validates the supplied values and rejects unknown fields.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class StoreTicketRequest(BaseRequest):
    """Customer-supplied ticket subject, opening message, and category.

    Pydantic validates the supplied values and rejects unknown fields.
    """

    title: str = Field(min_length=1, max_length=255)
    body: str = Field(min_length=1, max_length=10000)
    category: str | None = Field(default=None, max_length=100)
