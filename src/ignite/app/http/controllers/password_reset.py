"""Password reset controller.

This module exposes public endpoints for requesting and completing resets.
"""

from dishka import FromDishka

from ignite.app.actions.complete_password_reset import (
    CompletePasswordResetAction,
)
from ignite.app.actions.request_password_reset import RequestPasswordResetAction
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.complete_password_reset import (
    CompletePasswordResetRequest,
)
from ignite.app.http.requests.request_password_reset import (
    RequestPasswordResetRequest,
)

RESET_REQUEST_MESSAGE = (
    "If an account exists for that email, password reset instructions "
    "will be sent."
)


class PasswordResetController(Controller):
    """Request reset instructions and complete password resets.

    Account existence is not exposed by the request endpoint.
    """

    async def request(
        self,
        request: RequestPasswordResetRequest,
        action: FromDishka[RequestPasswordResetAction],
    ) -> dict[str, str]:
        """Queue reset instructions without disclosing account existence.

        Args:
            request: Validated email address.
            action: Rate-limited reset request operation.

        Returns:
            A generic confirmation message.
        """
        await action.execute(email=request.email)
        return {"message": RESET_REQUEST_MESSAGE}

    async def reset(
        self,
        request: CompletePasswordResetRequest,
        action: FromDishka[CompletePasswordResetAction],
    ) -> None:
        """Consume a valid reset token and replace the password.

        Args:
            request: Validated reset token and new password.
            action: Operation that consumes the token and saves the password.
        """
        await action.execute(token=request.token, password=request.password)
