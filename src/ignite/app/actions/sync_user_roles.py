"""Sync user roles action.

This module implements the sync user roles action.
"""

from collections.abc import Sequence

from ignite.app.contracts.role_manager import RoleManager
from ignite.app.models.role import Role


class SyncUserRolesAction:
    """Replace a user's roles from values supplied by any delivery layer.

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
        role_ids: Sequence[int],
        *,
        actor_user_id: int | None = None,
    ) -> Sequence[Role]:
        """Assign ``role_ids`` to the user, replacing previous roles.

        Args:
            user_id: Identifier of the user.
            role_ids: Identifiers of the roles to assign.
            actor_user_id: Identifier of the user making the change.

        Returns:
            Every role assigned to the user afterwards.
        """
        return await self.roles.sync_roles(
            user_id,
            role_ids,
            actor_user_id=actor_user_id,
        )
