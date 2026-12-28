"""Invalid ticket assignee exception.

The error is safe to expose in the HTTP response.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class InvalidTicketAssigneeError(ApplicationError):
    """Raised when a ticket is assigned to a non-staff account.

    The error is safe to expose in the HTTP response.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_ticket_assignee"

    def __init__(self) -> None:
        """Build a generic error that does not reveal account data.

        The error is safe to expose in the HTTP response.
        """
        super().__init__("The assignee must have the agent or admin role.")
