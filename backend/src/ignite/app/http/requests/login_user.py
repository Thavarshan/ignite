"""Login request payload.

This module implements the login request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest
from ignite.app.rules import EMAIL_PATTERN


class LoginUserRequest(BaseRequest):
    """Validated payload for authenticating a user.

    Attributes:
        email: Email address.
        password: Password supplied by the caller.
    """

    email: str = Field(
        min_length=3,
        max_length=255,
        pattern=EMAIL_PATTERN,
    )
    password: str = Field(min_length=1, max_length=255)
