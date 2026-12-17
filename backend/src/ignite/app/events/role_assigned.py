"""Role assigned event.

This module implements the role assigned event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class RoleAssigned(Event):
    """A role was assigned to a user.

    Attributes:
        user_id: Identifier of the user
        role_id: Identifier of the role
    """

    user_id: int
    role_id: int
