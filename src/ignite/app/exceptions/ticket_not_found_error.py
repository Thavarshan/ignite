"""Missing support ticket exception.

The error is safe to expose in the HTTP response.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class TicketNotFoundError(ApplicationError):
    """Raised when a support ticket does not exist or is not visible.

    The error is safe to expose in the HTTP response.
    """

    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "ticket_not_found"

    def __init__(self, ticket_id: int | None = None) -> None:
        """Build a not-found error without disclosing ticket details.

        The error is safe to expose in the HTTP response.
        """
        message = (
            f"Ticket {ticket_id} not found."
            if ticket_id is not None
            else "Ticket not found."
        )
        super().__init__(message)
