"""Role event logger listener.

This module implements the role event logger listener.
"""

from ignite.app.events.event import Event
from ignite.app.events.role_assigned import RoleAssigned
from ignite.app.events.role_created import RoleCreated
from ignite.app.events.role_deleted import RoleDeleted
from ignite.app.events.role_unassigned import RoleUnassigned
from ignite.app.events.role_updated import RoleUpdated
from ignite.app.listeners.log_lifecycle_event import LogLifecycleEvent


class LogRoleEvent(LogLifecycleEvent):
    """Log role lifecycle events to the application log.

    Writes each configured event to the application log with its identifiers.
    """

    log_name = "role_event"
    events = (
        RoleCreated,
        RoleUpdated,
        RoleDeleted,
        RoleAssigned,
        RoleUnassigned,
    )
    identifier = "role_id"

    def context(self, event: Event) -> dict[str, object]:
        """Add the user_id of assignment events to the log context.

        Args:
            event: Event being logged.

        Returns:
            The identifying fields logged for ``event``.
        """
        context = super().context(event)
        if isinstance(event, (RoleAssigned, RoleUnassigned)):
            context["user_id"] = event.user_id
        return context
