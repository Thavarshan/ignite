"""Thread event logger listener.

This module implements the thread event logger listener.
"""

from ignite.app.events.thread_created import ThreadCreated
from ignite.app.events.thread_deleted import ThreadDeleted
from ignite.app.events.thread_updated import ThreadUpdated
from ignite.app.listeners.log_lifecycle_event import LogLifecycleEvent


class LogThreadEvent(LogLifecycleEvent):
    """Log thread lifecycle events to the application log.

    Writes each configured event to the application log with its identifiers.
    """

    log_name = "thread_event"
    events = (
        ThreadCreated,
        ThreadUpdated,
        ThreadDeleted,
    )
    identifier = "thread_id"
