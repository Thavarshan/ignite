"""Role created event.

This module implements the role created event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class RoleCreated(Event):
    """A new role was created.

    Attributes:
        role_id: Id
        name: Name of the record
        slug: Unique slug identifying the role
    """

    role_id: int
    name: str
    slug: str
