"""Store permission request payload.

This module implements the store permission request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class StorePermissionRequest(BaseRequest):
    """Validated payload for creating a permission.

    Attributes:
        name: Full permission name, such as ``users:read``.
        description: Description of the permission.
    """

    name: str = Field(min_length=1, max_length=255)
    description: str | None = Field(
        default=None,
        min_length=1,
        max_length=2000,
    )
