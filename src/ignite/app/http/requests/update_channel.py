"""Update channel request payload.

This module implements the update channel request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class UpdateChannelRequest(BaseRequest):
    """Validated payload for updating a channel.

    Attributes:
        name: Name of the record.
        description: Description of the channel.
    """

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(
        default=None,
        min_length=1,
        max_length=2000,
    )
