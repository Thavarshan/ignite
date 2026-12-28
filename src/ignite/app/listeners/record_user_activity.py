"""Translate domain events into durable user activity entries.

Only allowlisted event fields are written into timeline details.
"""

from ignite.app.contracts.activity_manager import ActivityManager
from ignite.app.contracts.listener import EventListener
from ignite.app.events import (
    PasswordChanged,
    PasswordResetRequested,
    ReplyCreated,
    RoleAssigned,
    RoleUnassigned,
    ThreadCreated,
    TicketAssigned,
    TicketCreated,
    TicketMessageCreated,
    TicketUpdated,
    UserAuthenticated,
    UserInvited,
    UserLoggedOut,
    UserRegistered,
    UserUpdated,
)
from ignite.app.events.event import Event

ActivityDetails = dict[str, object]
MappedActivity = tuple[int, str, ActivityDetails | None]


class RecordUserActivity(EventListener):
    """Store user-relevant events, excluding private content and secrets.

    Attributes:
        activities: Durable activity manager.
    """

    def __init__(self, activities: ActivityManager) -> None:
        """Store the durable activity manager.

        Args:
            activities: Manager that persists timeline entries.
        """
        self.activities = activities

    async def handle(self, event: Event) -> None:
        """Persist recognized events under their user subject.

        Args:
            event: Domain event delivered from the outbox.
        """
        mapped = _map_event(event)
        if mapped is None:
            return
        user_id, action, details = mapped

        actor_user_id = event.actor_user_id
        if actor_user_id is None and isinstance(
            event,
            (
                UserRegistered,
                UserUpdated,
                UserAuthenticated,
                UserLoggedOut,
                PasswordChanged,
                ThreadCreated,
                TicketAssigned,
                TicketCreated,
                TicketMessageCreated,
                TicketUpdated,
                ReplyCreated,
            ),
        ):
            actor_user_id = user_id
        await self.activities.record(
            event_id=event.event_id,
            user_id=user_id,
            actor_user_id=actor_user_id,
            action=action,
            details=details,
            occurred_at=event.occurred_at,
        )


def _map_event(event: Event) -> MappedActivity | None:
    """Map supported event types to a user, action and safe details."""
    for mapper in (
        _map_account_event,
        _map_access_event,
        _map_forum_content_event,
        _map_ticket_content_event,
    ):
        mapped = mapper(event)
        if mapped is not None:
            return mapped
    return None


def _map_account_event(event: Event) -> MappedActivity | None:
    """Map account, authentication, and password events.

    Args:
        event: Event to map.

    Returns:
        The user's action and allowlisted details, or ``None``.
    """
    if isinstance(event, UserRegistered):
        return event.user_id, "account.registered", None
    if isinstance(event, UserInvited):
        return event.user_id, "account.invited", None
    if isinstance(event, UserUpdated):
        return event.user_id, "account.updated", None
    if isinstance(event, UserAuthenticated):
        return event.user_id, "auth.login", None
    if isinstance(event, UserLoggedOut):
        return event.user_id, "auth.logout", None
    if isinstance(event, PasswordChanged):
        return (
            event.user_id,
            "security.password_changed",
            {"method": event.method},
        )
    if isinstance(event, PasswordResetRequested):
        return event.user_id, "security.password_reset_requested", None
    return None


def _map_access_event(event: Event) -> MappedActivity | None:
    """Map role assignment events.

    Args:
        event: Event to map.

    Returns:
        The user's role action and role identifier, or ``None``.
    """
    if isinstance(event, RoleAssigned):
        return event.user_id, "access.role_assigned", None
    if isinstance(event, RoleUnassigned):
        return event.user_id, "access.role_removed", None
    return None


def _map_forum_content_event(event: Event) -> MappedActivity | None:
    """Map thread and reply creation events without storing their bodies.

    Args:
        event: Event to map.

    Returns:
        The user's content action and safe details, or ``None``.
    """
    if isinstance(event, ThreadCreated):
        return (
            event.user_id,
            "content.thread_created",
            {"title": event.title},
        )
    if isinstance(event, ReplyCreated):
        return event.user_id, "content.reply_created", None
    return None


def _ticket_update_details(event: TicketUpdated) -> dict[str, object]:
    """Extract allowlisted changed ticket fields for timeline presentation."""
    details: dict[str, object] = {"ticket_id": event.ticket_id}
    for field in ("status", "priority", "category", "team"):
        value = getattr(event, field, None)
        if value is not None:
            details[field] = value
    return details


def _map_ticket_content_event(event: Event) -> MappedActivity | None:
    """Map support ticket events to safe timeline entries.

    Args:
        event: Event to map.

    Returns:
        The user's support ticket action and safe details, or ``None``.
    """
    if isinstance(event, TicketCreated):
        return (
            event.user_id,
            "support.ticket_created",
            {"title": event.title},
        )
    if isinstance(event, TicketUpdated):
        return (
            event.user_id,
            "support.ticket_updated",
            _ticket_update_details(event),
        )
    if isinstance(event, TicketAssigned):
        action = (
            "support.ticket_assigned"
            if event.assigned_to_id is not None
            else "support.ticket_unassigned"
        )
        assign_details: dict[str, object] = {"ticket_id": event.ticket_id}
        if event.assigned_to_id is not None:
            assign_details["assigned_to_id"] = event.assigned_to_id
        return (
            event.user_id,
            action,
            assign_details,
        )
    if isinstance(event, TicketMessageCreated):
        action = (
            "support.ticket_note_created"
            if event.is_internal
            else "support.ticket_message_created"
        )
        return (
            event.user_id,
            action,
            {"ticket_id": event.ticket_id},
        )
    return None
