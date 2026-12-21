"""Thread event broadcaster.

This module implements the thread event broadcaster.
"""

from ignite.app.enums.resource import Resource
from ignite.app.events.thread_created import ThreadCreated
from ignite.app.events.thread_deleted import ThreadDeleted
from ignite.app.events.thread_updated import ThreadUpdated
from ignite.app.listeners.broadcast_lifecycle_event import (
    BroadcastLifecycleEvent,
)


class BroadcastThreadEvent(BroadcastLifecycleEvent):
    """Broadcast thread lifecycle events to the ``threads`` channel.

    Relays the configured events to the channel without changing them.
    """

    channel = Resource.THREADS
    events = (
        ThreadCreated,
        ThreadUpdated,
        ThreadDeleted,
    )
