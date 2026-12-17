"""Missing channel exception.

This module implements the missing channel exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class ChannelNotFoundError(ApplicationError):
    """Raised when a channel cannot be found.

    Attributes:
        channel_id: Identifier of the channel.
    """

    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "channel_not_found"

    def __init__(self, channel_id: int | None = None) -> None:
        """Build the error for ``channel_id``, when one is known.

        Args:
            channel_id: Identifier of the channel.
        """
        self.channel_id = channel_id
        message = (
            f"Channel {channel_id} not found."
            if channel_id is not None
            else "Channel not found."
        )
        super().__init__(message)
