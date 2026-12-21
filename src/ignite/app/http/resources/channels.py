"""Channel collection resource.

This module implements the channel collection resource.
"""

from pydantic import BaseModel

from ignite.app.http.resources.channel import ChannelResource


class ChannelsResource(BaseModel):
    """Serialised collection of channels.

    Attributes:
        data: Channel records.
    """

    data: list[ChannelResource]
