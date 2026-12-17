"""Detach user role action.

This module implements the detach user role action.
"""

from ignite.app.contracts.role_manager import RoleManager


class DetachUserRoleAction:
    """Remove one role assignment from a user.

    Attributes:
        roles: Role manager.
    """

    def __init__(self, roles: RoleManager) -> None:
        """Store the role manager.

        Args:
            roles: Role manager.
        """
        self.roles: RoleManager = roles

    async def execute(self, user_id: int, role_id: int) -> None:
        """Remove the role with ``role_id`` from the user.

        Args:
            user_id: Identifier of the user.
            role_id: Identifier of the role.
        """
        await self.roles.detach_role(user_id, role_id)
