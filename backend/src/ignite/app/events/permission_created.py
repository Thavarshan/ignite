"""Permission created event.

This module implements the permission created event.
"""

from dataclasses import dataclass

from ignite.app.enums.resource import Resource
from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class PermissionCreated(Event):
    """A new permission was created.

    Attributes:
        permission_id: Id
        name: Full permission name, such as ``users:read``
        resource: Resource the permission targets
        action: Action granted, such as ``read``
    """

    permission_id: int
    name: str
    resource: Resource
    action: str
