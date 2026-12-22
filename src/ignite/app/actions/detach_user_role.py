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

    async def execute(
        self,
        user_id: int,
        role_id: int,
        *,
        actor_user_id: int | None = None,
    ) -> None:
        """Remove the role with ``role_id`` from the user.

        Args:
            user_id: Identifier of the user.
            role_id: Identifier of the role.
            actor_user_id: Identifier of the user making the change.
        """
        await self.roles.detach_role(
            user_id,
            role_id,
            actor_user_id=actor_user_id,
        )
