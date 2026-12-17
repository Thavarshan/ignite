"""Reply event logger listener.

This module implements the reply event logger listener.
"""

from ignite.app.events.reply_created import ReplyCreated
from ignite.app.events.reply_deleted import ReplyDeleted
from ignite.app.events.reply_updated import ReplyUpdated
from ignite.app.listeners.log_lifecycle_event import LogLifecycleEvent


class LogReplyEvent(LogLifecycleEvent):
    """Log reply lifecycle events to the application log.

    Writes each configured event to the application log with its identifiers.
    """

    log_name = "reply_event"
    events = (
        ReplyCreated,
        ReplyUpdated,
        ReplyDeleted,
    )
    identifier = "reply_id"
