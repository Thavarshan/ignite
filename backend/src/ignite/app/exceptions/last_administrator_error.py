"""Last administrator protection exception.

This module implements the last administrator protection exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class LastAdministratorError(ApplicationError):
    """Raised when a change would remove the last administrator.

    Removing the admin role from the only administrator would leave the
    application with no one able to manage roles or permissions.
    """

    status_code: ClassVar[int] = 409
    code: ClassVar[str] = "last_administrator"

    def __init__(self) -> None:
        """Build the error for the last administrator.

        The message names the admin role so clients can explain the refusal.
        """
        super().__init__("The last administrator cannot lose the admin role.")
