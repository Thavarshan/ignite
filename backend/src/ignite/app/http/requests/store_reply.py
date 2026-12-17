"""Store reply request payload.

This module implements the store reply request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class StoreReplyRequest(BaseRequest):
    """Validated payload for creating a reply.

    Attributes:
        body: Body text of the reply.
    """

    body: str = Field(min_length=1, max_length=10000)
