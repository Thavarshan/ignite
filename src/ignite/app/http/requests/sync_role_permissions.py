"""Sync role permissions request payload.

This module implements the sync role permissions request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class SyncRolePermissionsRequest(BaseRequest):
    """Validated payload for replacing a role's permissions.

    Attributes:
        permission_ids: Identifiers of the permissions to grant.
    """

    permission_ids: list[int] = Field(default_factory=list[int])
