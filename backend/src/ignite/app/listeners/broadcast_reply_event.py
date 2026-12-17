"""Reply event broadcaster.

This module implements the reply event broadcaster.
"""

from ignite.app.enums.resource import Resource
from ignite.app.events.reply_created import ReplyCreated
from ignite.app.events.reply_deleted import ReplyDeleted
from ignite.app.events.reply_updated import ReplyUpdated
from ignite.app.listeners.broadcast_lifecycle_event import (
    BroadcastLifecycleEvent,
)


class BroadcastReplyEvent(BroadcastLifecycleEvent):
    """Broadcast reply lifecycle events to the ``replies`` channel.

    Relays the configured events to the channel without changing them.
    """

    channel = Resource.REPLIES
    events = (
        ReplyCreated,
        ReplyUpdated,
        ReplyDeleted,
    )
