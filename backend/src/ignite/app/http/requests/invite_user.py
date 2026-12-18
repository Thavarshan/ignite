"""Invite user request payload.

This module implements the invite user request payload.
"""

from pydantic import Field

from ignite.app.enums.role import Role
from ignite.app.http.requests.base import BaseRequest
from ignite.app.rules import EMAIL_PATTERN


class InviteUserRequest(BaseRequest):
    """Validated payload for an administrator adding a user.

    Attributes:
        name: Name of the record.
        email: Email address.
        role: Predefined role assigned to the new user.
    """

    name: str = Field(min_length=1, max_length=255)
    email: str = Field(
        min_length=3,
        max_length=255,
        pattern=EMAIL_PATTERN,
    )
    role: Role = Field(default=Role.USER)
