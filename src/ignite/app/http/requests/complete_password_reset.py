"""Complete password reset payload.

This module validates the token and new password submitted by a user.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest
from ignite.app.rules import NewPassword


class CompletePasswordResetRequest(BaseRequest):
    """Validated payload for choosing a password from a reset link.

    Password rules are shared with account creation and password setup.
    """

    token: str = Field(min_length=1, max_length=255)
    password: NewPassword
