"""Authentication exception.

This module implements the authentication exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class AuthenticationError(ApplicationError):
    """Raised when a request is not authenticated.

    Attributes:
        message: Message text.
    """

    status_code: ClassVar[int] = 401
    code: ClassVar[str] = "unauthenticated"

    def __init__(self, message: str = "Unauthenticated.") -> None:
        """Build the authentication error.

        Args:
            message: Message text.
        """
        super().__init__(message)
        self.headers = {"WWW-Authenticate": "Bearer"}
