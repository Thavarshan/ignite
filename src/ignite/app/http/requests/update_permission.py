"""Update permission request payload.

This module implements the update permission request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class UpdatePermissionRequest(BaseRequest):
    """Validated payload for updating a permission.

    Attributes:
        name: Full permission name, such as ``users:read``.
        description: Description of the permission.
    """

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(
        default=None,
        min_length=1,
        max_length=2000,
    )
