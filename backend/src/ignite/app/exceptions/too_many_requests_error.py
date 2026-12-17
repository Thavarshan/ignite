"""Too many attempts exception.

This module implements the too many attempts exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class TooManyRequestsError(ApplicationError):
    """Raised when a client exceeds the configured request limit.

    Attributes:
        retry_after: Seconds the client should wait before retrying.
    """

    status_code: ClassVar[int] = 429
    code: ClassVar[str] = "too_many_requests"

    def __init__(
        self,
        retry_after: int = 60,
        message: str = "Too many attempts. Please try again later.",
    ) -> None:
        """Build the too-many-requests error.

        Args:
            retry_after: Seconds the client should wait before retrying.
            message: Message text.
        """
        super().__init__(message)
        self.retry_after = retry_after
        self.headers = {"Retry-After": str(retry_after)}
