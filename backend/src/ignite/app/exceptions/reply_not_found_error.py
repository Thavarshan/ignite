"""Missing reply exception.

This module implements the missing reply exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class ReplyNotFoundError(ApplicationError):
    """Raised when a reply cannot be found.

    Attributes:
        reply_id: Identifier of the reply.
    """

    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "reply_not_found"

    def __init__(self, reply_id: int | None = None) -> None:
        """Build the error for ``reply_id``, when one is known.

        Args:
            reply_id: Identifier of the reply.
        """
        self.reply_id = reply_id
        message = (
            f"Reply {reply_id} not found."
            if reply_id is not None
            else "Reply not found."
        )
        super().__init__(message)
