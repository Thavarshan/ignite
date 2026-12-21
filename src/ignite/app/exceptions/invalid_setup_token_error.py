"""Invalid password setup token exception.

This module implements the invalid password setup token exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class InvalidSetupTokenError(ApplicationError):
    """Raised when a password setup link is unknown, used or expired.

    The message is deliberately the same for all three cases.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_setup_token"

    def __init__(self) -> None:
        """Build the invalid setup token error.

        The same error is raised for unknown, used and expired links.
        """
        super().__init__("This password link is invalid or has expired.")
        self.errors = {
            "token": ["This password link is invalid or has expired."],
        }
