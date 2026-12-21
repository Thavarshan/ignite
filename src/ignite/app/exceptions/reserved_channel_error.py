"""Reserved channel protection exception.

This module implements the reserved channel protection exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class ReservedChannelError(ApplicationError):
    """Raised when a change would remove a channel the application relies on.

    The support channel receives support threads, so it cannot be deleted.
    """

    status_code: ClassVar[int] = 409
    code: ClassVar[str] = "reserved_channel"

    def __init__(self) -> None:
        """Build the error for a reserved channel.

        The message tells clients why the channel is kept.
        """
        super().__init__(
            "The support channel is reserved and cannot be deleted."
        )
