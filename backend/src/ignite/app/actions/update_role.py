"""Update role action.

This module implements the update role action.
"""

from ignite.app.contracts.role_manager import RoleManager
from ignite.app.models.role import Role


class UpdateRoleAction:
    """Update a role from values supplied by any delivery layer.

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
        role_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Role:
        """Update and return the role.

        Args:
            role_id: Identifier of the role.
            name: Name of the record.
            description: Description of the role.

        Returns:
            The role.
        """
        return await self.roles.update(
            role_id,
            name=name,
            description=description,
        )
