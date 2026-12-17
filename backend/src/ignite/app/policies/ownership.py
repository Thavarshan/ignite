"""Ownership policy for user-created records.

This module implements the ownership policy for user-created records.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.enums.permission_action import PermissionAction
from ignite.app.policies.access import allows_owned_action
from ignite.app.policies.shared_record import SharedRecordPolicy

if TYPE_CHECKING:
    from ignite.app.models.user import User


class OwnedRecordPolicy(SharedRecordPolicy):
    """Authorize access to records owned by their creator.

    Reading and creating follow ``SharedRecordPolicy``: they require
    the matching ``<resource>:<action>`` permission. Updating or
    deleting additionally requires ownership. Administrators bypass
    both the permission and ownership checks.
    """

    def update(self, user: User, owner_id: int) -> bool:
        """Allow updating only records owned by the user.

        Args:
            user: User record.
            owner_id: Identifier of the user who owns the record.

        Returns:
            Whether the condition holds.
        """
        return allows_owned_action(
            user,
            self.resource,
            PermissionAction.UPDATE,
            owner_id,
        )

    def delete(self, user: User, owner_id: int) -> bool:
        """Allow deleting only records owned by the user.

        Args:
            user: User record.
            owner_id: Identifier of the user who owns the record.

        Returns:
            Whether the condition holds.
        """
        return allows_owned_action(
            user,
            self.resource,
            PermissionAction.DELETE,
            owner_id,
        )
