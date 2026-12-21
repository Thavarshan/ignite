"""Detach role permission action.

This module implements the detach role permission action.
"""

from ignite.app.contracts.permission_manager import PermissionManager


class DetachRolePermissionAction:
    """Remove one permission grant from a role.

    Attributes:
        permissions: Permission manager.
    """

    def __init__(self, permissions: PermissionManager) -> None:
        """Store the permission manager.

        Args:
            permissions: Permission manager.
        """
        self.permissions: PermissionManager = permissions

    async def execute(self, role_id: int, permission_id: int) -> None:
        """Remove the permission with ``permission_id`` from the role.

        Args:
            role_id: Identifier of the role.
            permission_id: Identifier of the permission.
        """
        await self.permissions.detach_permission(role_id, permission_id)
