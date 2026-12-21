"""Channel event broadcaster.

This module implements the channel event broadcaster.
"""

from ignite.app.enums.resource import Resource
from ignite.app.events.channel_created import ChannelCreated
from ignite.app.events.channel_deleted import ChannelDeleted
from ignite.app.events.channel_updated import ChannelUpdated
from ignite.app.listeners.broadcast_lifecycle_event import (
    BroadcastLifecycleEvent,
)


class BroadcastChannelEvent(BroadcastLifecycleEvent):
    """Broadcast channel lifecycle events to the ``channels`` channel.

    Relays the configured events to the channel without changing them.
    """

    channel = Resource.CHANNELS
    events = (
        ChannelCreated,
        ChannelUpdated,
        ChannelDeleted,
    )
