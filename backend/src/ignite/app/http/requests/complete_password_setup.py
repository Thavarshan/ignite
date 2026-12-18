"""Complete password setup request payload.

This module implements the complete password setup request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest
from ignite.app.rules import NewPassword


class CompletePasswordSetupRequest(BaseRequest):
    """Validated payload for choosing a password from an invitation link.

    Attributes:
        token: Raw setup token from the invitation link.
        password: New password chosen by the user.
    """

    token: str = Field(min_length=1, max_length=255)
    password: NewPassword
