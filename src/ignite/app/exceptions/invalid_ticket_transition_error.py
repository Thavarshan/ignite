"""Invalid ticket lifecycle transition exception.

The error is safe to expose in the HTTP response.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class InvalidTicketTransitionError(ApplicationError):
    """Raised when a requested ticket state transition is not allowed.

    The error is safe to expose in the HTTP response.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_ticket_transition"

    def __init__(self, current: str, requested: str) -> None:
        """Build a safe error describing the rejected states.

        The error is safe to expose in the HTTP response.
        """
        super().__init__(
            f"A ticket cannot transition from [{current}] to [{requested}].",
        )
