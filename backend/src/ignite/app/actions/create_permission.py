"""Create permission action.

This module implements the create permission action.
"""

from ignite.app.contracts.permission_manager import PermissionManager
from ignite.app.models.permission import Permission


class CreatePermissionAction:
    """Create a permission from values supplied by any delivery layer.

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
        *,
        name: str,
        description: str | None = None,
    ) -> Permission:
        """Create and return a permission.

        Args:
            name: Full permission name, such as ``users:read``.
            description: Description of the permission.

        Returns:
            A permission.
        """
        return await self.permissions.create(
            name=name,
            description=description,
        )
