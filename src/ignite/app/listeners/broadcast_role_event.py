"""Role event broadcaster.

This module implements the role event broadcaster.
"""

from ignite.app.enums.resource import Resource
from ignite.app.events.role_created import RoleCreated
from ignite.app.events.role_deleted import RoleDeleted
from ignite.app.events.role_updated import RoleUpdated
from ignite.app.listeners.broadcast_lifecycle_event import (
    BroadcastLifecycleEvent,
)


class BroadcastRoleEvent(BroadcastLifecycleEvent):
    """Broadcast role lifecycle events to the ``roles`` channel.

    Relays the configured events to the channel without changing them.
    """

    channel = Resource.ROLES
    events = (
        RoleCreated,
        RoleUpdated,
        RoleDeleted,
    )
