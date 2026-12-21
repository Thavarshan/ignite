"""Sync user roles request payload.

This module implements the sync user roles request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class SyncUserRolesRequest(BaseRequest):
    """Validated payload for replacing a user's roles.

    Attributes:
        role_ids: Identifiers of the roles to assign.
    """

    role_ids: list[int] = Field(default_factory=list[int])
