"""Quota exceeded exception.

This module implements the quota exceeded exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class QuotaExceededError(ApplicationError):
    """Raised when a user has used up their AI allowance.

    Attributes:
        retry_after: Seconds until the allowance can be used again.
    """

    status_code: ClassVar[int] = 429
    code: ClassVar[str] = "quota_exceeded"

    def __init__(
        self,
        retry_after: int,
        message: str = "You have reached your AI usage limit. Try again later.",
    ) -> None:
        """Build the quota error.

        Args:
            retry_after: Seconds until the allowance can be used again.
            message: Message text.
        """
        super().__init__(message)
        self.retry_after = retry_after
        self.headers = {"Retry-After": str(retry_after)}
