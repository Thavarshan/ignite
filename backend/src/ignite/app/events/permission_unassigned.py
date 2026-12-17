"""Permission unassigned event.

This module implements the permission unassigned event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class PermissionUnassigned(Event):
    """A permission was removed from a role.

    Attributes:
        role_id: Identifier of the role
        permission_id: Identifier of the permission
    """

    role_id: int
    permission_id: int
