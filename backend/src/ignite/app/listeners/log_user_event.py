"""User event logger listener.

This module implements the user event logger listener.
"""

from ignite.app.events.user_authenticated import UserAuthenticated
from ignite.app.events.user_deleted import UserDeleted
from ignite.app.events.user_logged_out import UserLoggedOut
from ignite.app.events.user_registered import UserRegistered
from ignite.app.events.user_updated import UserUpdated
from ignite.app.listeners.log_lifecycle_event import LogLifecycleEvent


class LogUserEvent(LogLifecycleEvent):
    """Log user lifecycle events to the application log.

    Writes each configured event to the application log with its identifiers.
    """

    log_name = "user_event"
    events = (
        UserRegistered,
        UserUpdated,
        UserDeleted,
        UserAuthenticated,
        UserLoggedOut,
    )
    identifier = "user_id"
