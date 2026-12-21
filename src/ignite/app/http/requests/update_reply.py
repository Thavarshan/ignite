"""Update reply request payload.

This module implements the update reply request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class UpdateReplyRequest(BaseRequest):
    """Validated payload for updating a reply.

    Attributes:
        body: Body text of the reply.
    """

    body: str | None = Field(default=None, min_length=1, max_length=10000)
