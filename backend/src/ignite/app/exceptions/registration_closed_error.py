"""Registration closed exception.

This module implements the registration closed exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class RegistrationClosedError(ApplicationError):
    """Raised when anonymous sign-up is turned off.

    Attributes:
        message: Message text.
    """

    status_code: ClassVar[int] = 403
    code: ClassVar[str] = "registration_closed"

    def __init__(
        self,
        message: str = "Registration is closed. Ask an administrator.",
    ) -> None:
        """Build the registration closed error.

        Args:
            message: Message text.
        """
        super().__init__(message)
