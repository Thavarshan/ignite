"""Update permission action.

This module implements the update permission action.
"""

from ignite.app.contracts.permission_manager import PermissionManager
from ignite.app.models.permission import Permission


class UpdatePermissionAction:
    """Update a permission from values supplied by any delivery layer.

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
        permission_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Permission:
        """Update and return the permission.

        Args:
            permission_id: Identifier of the permission.
            name: Full permission name, such as ``users:read``.
            description: Description of the permission.

        Returns:
            The permission.
        """
        return await self.permissions.update(
            permission_id,
            name=name,
            description=description,
        )
