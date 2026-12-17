"""Update thread request payload.

This module implements the update thread request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class UpdateThreadRequest(BaseRequest):
    """Validated payload for updating a thread.

    Attributes:
        title: Title of the thread.
        body: Body text of the opening post.
    """

    title: str | None = Field(default=None, min_length=1, max_length=255)
    body: str | None = Field(default=None, min_length=1, max_length=10000)
