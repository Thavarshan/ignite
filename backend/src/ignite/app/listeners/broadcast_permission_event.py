"""Permission event broadcaster.

This module implements the permission event broadcaster.
"""

from ignite.app.enums.resource import Resource
from ignite.app.events.permission_created import PermissionCreated
from ignite.app.events.permission_deleted import PermissionDeleted
from ignite.app.events.permission_updated import PermissionUpdated
from ignite.app.listeners.broadcast_lifecycle_event import (
    BroadcastLifecycleEvent,
)


class BroadcastPermissionEvent(BroadcastLifecycleEvent):
    """Broadcast permission lifecycle events to the ``permissions`` channel.

    Relays the configured events to the channel without changing them.
    """

    channel = Resource.PERMISSIONS
    events = (
        PermissionCreated,
        PermissionUpdated,
        PermissionDeleted,
    )
