"""Update user request payload.

This module implements the update user request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest
from ignite.app.rules import EMAIL_PATTERN


class UpdateUserRequest(BaseRequest):
    """Validated payload for updating a user.

    Attributes:
        name: Name of the record.
        email: Email address.
        password: Password supplied by the caller.
    """

    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: str | None = Field(
        default=None,
        min_length=3,
        max_length=255,
        pattern=EMAIL_PATTERN,
    )
    password: str | None = Field(default=None, min_length=8, max_length=255)
