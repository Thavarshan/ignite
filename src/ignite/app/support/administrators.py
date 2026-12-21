"""Administrator safeguards shared by role and user services.

This module implements the checks that keep at least one administrator
in the application.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.enums.role import Role as RoleName
from ignite.app.exceptions import LastAdministratorError

if TYPE_CHECKING:
    from ignite.app.contracts.role_repository import RoleRepository


async def ensure_another_administrator(
    roles: RoleRepository,
    user_id: int,
) -> None:
    """Raise unless an administrator other than ``user_id`` exists.

    Args:
        roles: Role repository.
        user_id: Identifier of the administrator being changed.

    Raises:
        LastAdministratorError: When ``user_id`` is the only administrator.
    """
    others = [
        other
        for other in await roles.user_ids_for_slug(RoleName.ADMIN.value)
        if other != user_id
    ]
    if not others:
        raise LastAdministratorError
