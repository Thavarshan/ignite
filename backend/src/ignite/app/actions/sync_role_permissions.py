"""Sync role permissions action.

This module implements the sync role permissions action.
"""

from collections.abc import Sequence

from ignite.app.contracts.permission_manager import PermissionManager
from ignite.app.models.permission import Permission


class SyncRolePermissionsAction:
    """Replace a role's permissions from values supplied by any delivery layer.

    Attributes:
        permissions: Permission manager.
    """

    def __init__(self, permissions: PermissionManager) -> None:
        """Store the permission manager.

        Args:
            permissions: Permission manager.
        """
        self.permissions: PermissionManager = permissions

    async def execute(
        self,
        role_id: int,
        permission_ids: Sequence[int],
    ) -> Sequence[Permission]:
        """Grant ``permission_ids`` to the role, replacing previous grants.

        Args:
            role_id: Identifier of the role.
            permission_ids: Identifiers of the permissions to grant.

        Returns:
            Every permission granted to the role afterwards.
        """
        return await self.permissions.sync_permissions(
            role_id,
            permission_ids,
        )
