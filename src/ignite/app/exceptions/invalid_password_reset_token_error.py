"""Invalid password reset token exception.

This exception deliberately uses the same message for all invalid links.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class InvalidPasswordResetTokenError(ApplicationError):
    """Raised when a reset link is unknown, used, or expired.

    The public response does not distinguish among these conditions.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_password_reset_token"

    def __init__(self) -> None:
        """Build a non-specific invalid or expired reset-link error.

        The token field receives the same message for every invalid case.
        """
        super().__init__("This password reset link is invalid or has expired.")
        self.errors = {
            "token": ["This password reset link is invalid or has expired."],
        }
