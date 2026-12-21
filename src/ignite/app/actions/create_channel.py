"""Create channel action.

This module implements the create channel action.
"""

from ignite.app.contracts.channel_manager import (
    ChannelManager,
)
from ignite.app.models.channel import Channel


class CreateChannelAction:
    """Create a channel from values supplied by any delivery layer.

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
        *,
        name: str,
        description: str | None = None,
        user_id: int,
    ) -> Channel:
        """Create and return a channel.

        Args:
            name: Name of the record.
            description: Description of the channel.
            user_id: Identifier of the user creating the channel.

        Returns:
            A channel.
        """
        return await self.channels.create(
            name=name,
            description=description,
            user_id=user_id,
        )
