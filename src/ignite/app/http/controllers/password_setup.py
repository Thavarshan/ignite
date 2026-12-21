"""Password setup controller.

This module implements the password setup controller.
"""

from dishka import FromDishka

from ignite.app.actions.complete_password_setup import (
    CompletePasswordSetupAction,
)
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.complete_password_setup import (
    CompletePasswordSetupRequest,
)


class PasswordSetupController(Controller):
    """Let invited users choose their password.

    Invitations are single-use links, so no signed-in user is needed.
    """

    async def store(
        self,
        request: CompletePasswordSetupRequest,
        action: FromDishka[CompletePasswordSetupAction],
    ) -> None:
        """Set the password for an invitation link.

        Args:
            request: Validated token and new password.
            action: Action to perform.
        """
        await action.execute(token=request.token, password=request.password)
