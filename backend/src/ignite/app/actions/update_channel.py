"""Update channel action.

This module implements the update channel action.
"""

from ignite.app.contracts.channel_manager import (
    ChannelManager,
)
from ignite.app.models.channel import Channel


class UpdateChannelAction:
    """Update a channel from values supplied by any delivery layer.

    Attributes:
        channels: Channel manager.
    """

    def __init__(self, channels: ChannelManager) -> None:
        """Store the channel manager.

        Args:
            channels: Channel manager.
        """
        self.channels: ChannelManager = channels

    async def execute(
        self,
        channel_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Channel:
        """Update and return the channel.

        Args:
            channel_id: Identifier of the channel.
            name: Name of the record.
            description: Description of the channel.

        Returns:
            The channel.
        """
        return await self.channels.update(
            channel_id,
            name=name,
            description=description,
        )
