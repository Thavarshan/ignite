"""Store thread request payload.

This module implements the store thread request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class StoreThreadRequest(BaseRequest):
    """Validated payload for creating a thread.

    Attributes:
        title: Title of the thread.
        body: Body text of the opening post.
    """

    title: str = Field(min_length=1, max_length=255)
    body: str = Field(min_length=1, max_length=10000)
