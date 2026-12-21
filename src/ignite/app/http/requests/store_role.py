"""Store role request payload.

This module implements the store role request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class StoreRoleRequest(BaseRequest):
    """Validated payload for creating a role.

    Attributes:
        name: Name of the record.
        description: Description of the role.
    """

    name: str = Field(min_length=1, max_length=255)
    description: str | None = Field(
        default=None,
        min_length=1,
        max_length=2000,
    )
