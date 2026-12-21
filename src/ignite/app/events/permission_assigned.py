"""Permission assigned event.

This module implements the permission assigned event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class PermissionAssigned(Event):
    """A permission was granted to a role.

    Attributes:
        role_id: Identifier of the role
        permission_id: Identifier of the permission
    """

    role_id: int
    permission_id: int
