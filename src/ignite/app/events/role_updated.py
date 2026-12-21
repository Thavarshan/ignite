"""Role updated event.

This module implements the role updated event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class RoleUpdated(Event):
    """A role was updated.

    Attributes:
        role_id: Id
        name: Name of the record
        slug: Unique slug identifying the role
    """

    role_id: int
    name: str
    slug: str
