"""User event broadcaster.

This module implements the user event broadcaster.
"""

from ignite.app.enums.resource import Resource
from ignite.app.events.user_deleted import UserDeleted
from ignite.app.events.user_registered import UserRegistered
from ignite.app.events.user_updated import UserUpdated
from ignite.app.listeners.broadcast_lifecycle_event import (
    BroadcastLifecycleEvent,
)


class BroadcastUserEvent(BroadcastLifecycleEvent):
    """Broadcast user lifecycle events to the ``users`` channel.

    Relays the configured events to the channel without changing them.
    """

    channel = Resource.USERS
    events = (
        UserRegistered,
        UserUpdated,
        UserDeleted,
    )
