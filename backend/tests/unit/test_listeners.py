"""Tests for domain event listeners."""

from ignite.app.enums.resource import Resource
from ignite.app.events import (
    ChannelCreated,
    ChannelDeleted,
    Event,
    PermissionAssigned,
    PermissionCreated,
    ReplyCreated,
    RoleAssigned,
    RoleCreated,
    RoleUnassigned,
    ThreadCreated,
    ThreadDeleted,
    UserAuthenticated,
    UserDeleted,
    UserRegistered,
    UserUpdated,
)
from ignite.app.jobs import (
    SendAccountDeletedEmailJob,
    SendAccountUpdatedEmailJob,
    SendWelcomeEmailJob,
)
from ignite.app.listeners import (
    BroadcastChannelEvent,
    BroadcastPermissionEvent,
    BroadcastReplyEvent,
    BroadcastRoleEvent,
    BroadcastThreadEvent,
    BroadcastUserEvent,
    LogChannelEvent,
    LogPermissionEvent,
    LogReplyEvent,
    LogRoleEvent,
    LogThreadEvent,
    LogUserEvent,
    NotifyAccountChange,
    SendAccountDeletedEmail,
    SendAccountUpdatedEmail,
    SendWelcomeEmail,
)
from ignite.app.notifications import AccountChangedNotification
from tests.unit.fakes import (
    RecordingBroadcaster,
    RecordingJobDispatcher,
    RecordingNotifier,
)

REGISTERED = UserRegistered(
    user_id=1,
    name="Ada",
    email="ada@example.com",
)
UPDATED = UserUpdated(user_id=1, name="Ada", email="ada@example.com")
DELETED = UserDeleted(user_id=1, name="Ada", email="ada@example.com")
AUTHENTICATED = UserAuthenticated(user_id=1, email="ada@example.com")


async def test_welcome_email_listener() -> None:
    """Queue a welcome email for registrations only."""
    jobs = RecordingJobDispatcher()
    listener = SendWelcomeEmail(jobs)

    await listener.handle(REGISTERED)
    await listener.handle(UPDATED)

    assert len(jobs.jobs) == 1
    job, delay = jobs.jobs[0]
    assert isinstance(job, SendWelcomeEmailJob)
    assert job.email == "ada@example.com"
    assert delay == 0.0


async def test_account_updated_email_listener() -> None:
    """Queue an account-update email for updates only."""
    jobs = RecordingJobDispatcher()
    listener = SendAccountUpdatedEmail(jobs)

    await listener.handle(UPDATED)
    await listener.handle(REGISTERED)

    assert len(jobs.jobs) == 1
    assert isinstance(jobs.jobs[0][0], SendAccountUpdatedEmailJob)


async def test_account_deleted_email_listener() -> None:
    """Queue an account-deletion email for deletions only."""
    jobs = RecordingJobDispatcher()
    listener = SendAccountDeletedEmail(jobs)

    await listener.handle(DELETED)
    await listener.handle(UPDATED)

    assert len(jobs.jobs) == 1
    assert isinstance(jobs.jobs[0][0], SendAccountDeletedEmailJob)


async def test_notification_listener_handles_account_lifecycle() -> None:
    """Notify the user for every account change."""
    notifier = RecordingNotifier()
    listener = NotifyAccountChange(notifier)

    await listener.handle(REGISTERED)
    await listener.handle(UPDATED)
    await listener.handle(DELETED)
    await listener.handle(AUTHENTICATED)

    assert len(notifier.notifications) == 3
    assert all(
        isinstance(item, AccountChangedNotification)
        for item in notifier.notifications
    )
    assert notifier.notifications[0].message == "Welcome to Ignite."


async def test_broadcast_listener_handles_account_lifecycle() -> None:
    """Broadcast account lifecycle events to the users channel."""
    broadcaster = RecordingBroadcaster()
    listener = BroadcastUserEvent(broadcaster)

    await listener.handle(REGISTERED)
    await listener.handle(AUTHENTICATED)

    assert broadcaster.broadcasts == [("users", REGISTERED)]


async def test_log_listener_handles_every_user_event() -> None:
    """Log every supported user event without raising."""
    listener = LogUserEvent()

    await listener.handle(REGISTERED)
    await listener.handle(UPDATED)
    await listener.handle(DELETED)
    await listener.handle(AUTHENTICATED)
    await listener.handle(Event())


async def test_broadcast_listener_handles_forum_lifecycle() -> None:
    """Broadcast forum and role events to their resource channels."""
    broadcaster = RecordingBroadcaster()
    channel_created = ChannelCreated(
        channel_id=1,
        name="General",
        slug="general",
        user_id=1,
    )
    thread_created = ThreadCreated(
        thread_id=1,
        title="Hello",
        slug="hello",
        channel_id=1,
        user_id=1,
    )
    reply_created = ReplyCreated(reply_id=1, thread_id=1, user_id=1)
    role_created = RoleCreated(role_id=1, name="Editor", slug="editor")
    permission_created = PermissionCreated(
        permission_id=1,
        name="users:read",
        resource=Resource.USERS,
        action="read",
    )

    await BroadcastChannelEvent(broadcaster).handle(channel_created)
    await BroadcastThreadEvent(broadcaster).handle(thread_created)
    await BroadcastReplyEvent(broadcaster).handle(reply_created)
    await BroadcastRoleEvent(broadcaster).handle(role_created)
    await BroadcastPermissionEvent(broadcaster).handle(permission_created)
    await BroadcastRoleEvent(broadcaster).handle(AUTHENTICATED)
    await BroadcastThreadEvent(broadcaster).handle(REGISTERED)
    await BroadcastReplyEvent(broadcaster).handle(REGISTERED)
    await BroadcastChannelEvent(broadcaster).handle(
        ThreadDeleted(
            thread_id=1,
            title="Hello",
            slug="hello",
            channel_id=1,
            user_id=1,
        ),
    )

    assert broadcaster.broadcasts == [
        ("channels", channel_created),
        ("threads", thread_created),
        ("replies", reply_created),
        ("roles", role_created),
        ("permissions", permission_created),
    ]


async def test_log_listeners_handle_resource_events() -> None:
    """Log resource events and ignore unrelated events."""
    await LogChannelEvent().handle(
        ChannelDeleted(
            channel_id=1,
            name="General",
            slug="general",
            user_id=1,
        ),
    )
    await LogThreadEvent().handle(
        ThreadCreated(
            thread_id=1,
            title="Hello",
            slug="hello",
            channel_id=1,
            user_id=1,
        ),
    )
    await LogReplyEvent().handle(
        ReplyCreated(reply_id=1, thread_id=1, user_id=1),
    )
    await LogRoleEvent().handle(
        RoleCreated(role_id=1, name="Editor", slug="editor"),
    )
    await LogRoleEvent().handle(RoleAssigned(user_id=1, role_id=1))
    await LogRoleEvent().handle(RoleUnassigned(user_id=1, role_id=1))
    await LogPermissionEvent().handle(
        PermissionCreated(
            permission_id=1,
            name="users:read",
            resource=Resource.USERS,
            action="read",
        ),
    )
    await LogPermissionEvent().handle(
        PermissionAssigned(role_id=1, permission_id=1),
    )
    await BroadcastPermissionEvent(RecordingBroadcaster()).handle(Event())
    await LogChannelEvent().handle(Event())
    await LogThreadEvent().handle(Event())
    await LogReplyEvent().handle(REGISTERED)
    await LogRoleEvent().handle(Event())
    await LogPermissionEvent().handle(Event())
