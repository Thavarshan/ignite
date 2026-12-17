"""Delete role action.

This module implements the delete role action.
"""

from ignite.app.contracts.role_manager import RoleManager


class DeleteRoleAction:
    """Delete a role by identifier.

    Attributes:
        roles: Role manager.
    """

    def __init__(self, roles: RoleManager) -> None:
        """Store the role manager.

        Args:
            roles: Role manager.
        """
        self.roles: RoleManager = roles

    async def execute(self, role_id: int) -> None:
        """Delete the role with ``role_id``.

        Args:
            role_id: Identifier of the role.
        """
        await self.roles.delete(role_id)
