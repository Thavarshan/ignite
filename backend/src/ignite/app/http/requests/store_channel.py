"""Store channel request payload.

This module implements the store channel request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class StoreChannelRequest(BaseRequest):
    """Validated payload for creating a channel.

    Attributes:
        name: Name of the record.
        description: Description of the channel.
    """

    name: str = Field(min_length=1, max_length=255)
    description: str | None = Field(
        default=None,
        min_length=1,
        max_length=2000,
    )
