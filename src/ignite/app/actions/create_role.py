"""Create role action.

This module implements the create role action.
"""

from ignite.app.contracts.role_manager import RoleManager
from ignite.app.models.role import Role


class CreateRoleAction:
    """Create a role from values supplied by any delivery layer.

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
        *,
        name: str,
        description: str | None = None,
    ) -> Role:
        """Create and return a role.

        Args:
            name: Name of the record.
            description: Description of the role.

        Returns:
            A role.
        """
        return await self.roles.create(
            name=name,
            description=description,
        )
