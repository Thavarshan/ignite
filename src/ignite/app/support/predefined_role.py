"""Predefined role helper.

This module implements the predefined role helper.
"""

from ignite.app.contracts.role_manager import RoleManager
from ignite.app.enums.role import Role
from ignite.app.exceptions import RoleNotFoundError


async def assign_predefined_role(
    roles: RoleManager,
    user_id: int,
    role: Role,
    *,
    actor_user_id: int | None = None,
) -> None:
    """Attach the seeded role matching ``role`` to the user.

    The default role is skipped when it has not been seeded yet; an explicitly
    requested elevated role must exist.

    Args:
        roles: Role manager that owns the role assignments.
        user_id: Identifier of the user receiving the role.
        role: Predefined role to assign.
        actor_user_id: Identifier of the user assigning the role.

    Raises:
        RoleNotFoundError: When an elevated role has not been seeded.
    """
    match = next(
        (item for item in await roles.list() if item.slug == role.value),
        None,
    )
    if match is None:
        if role is not Role.USER:
            raise RoleNotFoundError
        return
    await roles.sync_roles(
        user_id,
        [match.id],
        actor_user_id=actor_user_id,
    )
