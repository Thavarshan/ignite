"""Delete channel action.

This module implements the delete channel action.
"""

from ignite.app.contracts.channel_manager import (
    ChannelManager,
)


class DeleteChannelAction:
    """Delete a channel by identifier.

    Attributes:
        channels: Channel manager.
    """

    def __init__(self, channels: ChannelManager) -> None:
        """Store the channel manager.

        Args:
            channels: Channel manager.
        """
        self.channels: ChannelManager = channels

    async def execute(self, channel_id: int) -> None:
        """Delete the channel with ``channel_id``.

        Args:
            channel_id: Identifier of the channel.
        """
        await self.channels.delete(channel_id)
