"""Delete permission action.

This module implements the delete permission action.
"""

from ignite.app.contracts.permission_manager import PermissionManager


class DeletePermissionAction:
    """Delete a permission by identifier.

    Attributes:
        permissions: Permission manager.
    """

    def __init__(self, permissions: PermissionManager) -> None:
        """Store the permission manager.

        Args:
            permissions: Permission manager.
        """
        self.permissions: PermissionManager = permissions

    async def execute(self, permission_id: int) -> None:
        """Delete the permission with ``permission_id``.

        Args:
            permission_id: Identifier of the permission.
        """
        await self.permissions.delete(permission_id)
