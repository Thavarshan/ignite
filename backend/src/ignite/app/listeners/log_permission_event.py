"""Permission event logger listener.

This module implements the permission event logger listener.
"""

from ignite.app.events.event import Event
from ignite.app.events.permission_assigned import PermissionAssigned
from ignite.app.events.permission_created import PermissionCreated
from ignite.app.events.permission_deleted import PermissionDeleted
from ignite.app.events.permission_unassigned import PermissionUnassigned
from ignite.app.events.permission_updated import PermissionUpdated
from ignite.app.listeners.log_lifecycle_event import LogLifecycleEvent


class LogPermissionEvent(LogLifecycleEvent):
    """Log permission lifecycle events to the application log.

    Writes each configured event to the application log with its identifiers.
    """

    log_name = "permission_event"
    events = (
        PermissionCreated,
        PermissionUpdated,
        PermissionDeleted,
        PermissionAssigned,
        PermissionUnassigned,
    )
    identifier = "permission_id"

    def context(self, event: Event) -> dict[str, object]:
        """Add the role_id of assignment events to the log context.

        Args:
            event: Event being logged.

        Returns:
            The identifying fields logged for ``event``.
        """
        context = super().context(event)
        if isinstance(event, (PermissionAssigned, PermissionUnassigned)):
            context["role_id"] = event.role_id
        return context
