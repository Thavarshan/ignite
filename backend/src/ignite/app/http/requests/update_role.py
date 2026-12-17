"""Update role request payload.

This module implements the update role request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class UpdateRoleRequest(BaseRequest):
    """Validated payload for updating a role.

    Attributes:
        name: Name of the record.
        description: Description of the role.
    """

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(
        default=None,
        min_length=1,
        max_length=2000,
    )
