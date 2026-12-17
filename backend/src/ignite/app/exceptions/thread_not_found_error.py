"""Missing thread exception.

This module implements the missing thread exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class ThreadNotFoundError(ApplicationError):
    """Raised when a thread cannot be found.

    Attributes:
        thread_id: Identifier of the thread.
    """

    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "thread_not_found"

    def __init__(self, thread_id: int | None = None) -> None:
        """Build the error for ``thread_id``, when one is known.

        Args:
            thread_id: Identifier of the thread.
        """
        self.thread_id = thread_id
        message = (
            f"Thread {thread_id} not found."
            if thread_id is not None
            else "Thread not found."
        )
        super().__init__(message)
