"""Channel event logger listener.

This module implements the channel event logger listener.
"""

from ignite.app.events.channel_created import ChannelCreated
from ignite.app.events.channel_deleted import ChannelDeleted
from ignite.app.events.channel_updated import ChannelUpdated
from ignite.app.listeners.log_lifecycle_event import LogLifecycleEvent


class LogChannelEvent(LogLifecycleEvent):
    """Log channel lifecycle events to the application log.

    Writes each configured event to the application log with its identifiers.
    """

    log_name = "channel_event"
    events = (
        ChannelCreated,
        ChannelUpdated,
        ChannelDeleted,
    )
    identifier = "channel_id"
