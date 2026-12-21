"""Invitation not pending exception.

This module implements the invitation not pending exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class InvitationNotPendingError(ApplicationError):
    """Raised when an invitation is resent to a user who already set a password.

    Resending is only for accounts that still wait on their invitation, so it
    cannot be used to reset another user's password.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invitation_not_pending"

    def __init__(self) -> None:
        """Build the invitation not pending error.

        The user has already set a password, so there is nothing to resend.
        """
        message = "This user has already set a password."
        super().__init__(message)
        self.errors = {"invitation": [message]}
