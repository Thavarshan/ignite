"""Tests for the listeners that notify users about forum and role activity."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.events import (
    ReplyCreated,
    RoleAssigned,
    RoleUnassigned,
    ThreadCreated,
    TicketAssigned,
    TicketMessageCreated,
    TicketUpdated,
)
from ignite.app.jobs import (
    SendReplyPostedEmailJob,
    SendRoleChangedEmailJob,
    SendThreadAssignedEmailJob,
    SendTicketAssignedEmailJob,
    SendTicketReplyEmailJob,
    SendTicketStatusUpdatedEmailJob,
)
from ignite.app.listeners.notify_assigned_agent import NotifyAssignedAgent
from ignite.app.listeners.notify_reply_author import NotifyReplyAuthor
from ignite.app.listeners.notify_role_change import NotifyRoleChange
from ignite.app.listeners.notify_ticket_requester import NotifyTicketRequester
from ignite.app.repositories.role import SqlRoleRepository
from ignite.app.repositories.thread import SqlThreadRepository
from ignite.app.repositories.user import SqlUserRepository
from tests.unit.fakes import (
    RecordingDispatcher,
    RecordingJobDispatcher,
    RecordingMailer,
    RecordingNotifier,
    build_channel_service,
    build_role_service,
    build_thread_service,
    build_user_service,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from ignite.app.models.user import User


async def _users(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> tuple[User, User]:
    users = build_user_service(session, dispatcher)
    author = await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    replier = await users.create(
        name="Grace",
        email="grace@example.com",
        password="password123",
    )
    return author, replier


async def test_reply_author_is_notified_of_other_users_replies(
    session: AsyncSession,
) -> None:
    """Notify and mail a thread's author about a reply from someone else."""
    dispatcher = RecordingDispatcher()
    author, replier = await _users(session, dispatcher)
    channel = await build_channel_service(session, dispatcher).create(
        name="General",
        user_id=author.id,
    )
    thread = await build_thread_service(session, dispatcher).create(
        channel_id=channel.id,
        user_id=author.id,
        title="Hello",
        body="Opening post",
    )
    jobs = RecordingJobDispatcher()
    notifier = RecordingNotifier()
    listener = NotifyReplyAuthor(
        jobs,
        notifier,
        SqlThreadRepository(session),
        SqlUserRepository(session),
    )

    await listener.handle(
        ReplyCreated(reply_id=1, thread_id=thread.id, user_id=replier.id),
    )
    await listener.handle(
        ReplyCreated(reply_id=2, thread_id=thread.id, user_id=author.id),
    )

    assert [item.recipient for item in notifier.notifications] == [
        "ada@example.com",
    ]
    assert len(jobs.jobs) == 1
    job, _ = jobs.jobs[0]
    assert isinstance(job, SendReplyPostedEmailJob)
    assert job.email == "ada@example.com"
    assert job.thread_title == "Hello"


async def test_elevated_role_changes_notify_the_user(
    session: AsyncSession,
) -> None:
    """Notify a user when an elevated role is granted or removed."""
    dispatcher = RecordingDispatcher()
    author, _ = await _users(session, dispatcher)
    roles = build_role_service(session, dispatcher)
    agent = await roles.create(name="Agent")
    default = await roles.create(name="User")
    jobs = RecordingJobDispatcher()
    notifier = RecordingNotifier()
    listener = NotifyRoleChange(
        jobs,
        notifier,
        SqlRoleRepository(session),
        SqlUserRepository(session),
    )

    await listener.handle(RoleAssigned(user_id=author.id, role_id=default.id))
    await listener.handle(RoleAssigned(user_id=author.id, role_id=agent.id))
    await listener.handle(RoleUnassigned(user_id=author.id, role_id=agent.id))

    assert len(notifier.notifications) == 2
    assert len(jobs.jobs) == 2
    granted, _ = jobs.jobs[0]
    removed, _ = jobs.jobs[1]
    assert isinstance(granted, SendRoleChangedEmailJob)
    assert granted.assigned is True
    assert isinstance(removed, SendRoleChangedEmailJob)
    assert removed.assigned is False
    assert removed.role_name == "Agent"


async def test_assigned_agent_is_notified_of_new_support_threads(
    session: AsyncSession,
) -> None:
    """Notify the agent a support thread was assigned to."""
    dispatcher = RecordingDispatcher()
    author, agent = await _users(session, dispatcher)
    jobs = RecordingJobDispatcher()
    notifier = RecordingNotifier()
    listener = NotifyAssignedAgent(
        jobs,
        notifier,
        SqlUserRepository(session),
    )

    await listener.handle(
        ThreadCreated(
            thread_id=7,
            title="Refund",
            slug="refund",
            channel_id=1,
            user_id=author.id,
            assigned_to_id=agent.id,
        ),
    )
    await listener.handle(
        ThreadCreated(
            thread_id=8,
            title="Mine",
            slug="mine",
            channel_id=1,
            user_id=agent.id,
            assigned_to_id=agent.id,
        ),
    )
    await listener.handle(
        ThreadCreated(
            thread_id=9,
            title="Open",
            slug="open",
            channel_id=1,
            user_id=author.id,
        ),
    )

    assert [item.recipient for item in notifier.notifications] == [
        "grace@example.com",
    ]
    assert len(jobs.jobs) == 1
    job, _ = jobs.jobs[0]
    assert isinstance(job, SendThreadAssignedEmailJob)
    assert job.thread_title == "Refund"
    assert job.thread_id == 7


async def test_ticket_assigned_notifies_agent(
    session: AsyncSession,
) -> None:
    """Notify the agent when a support ticket is assigned to them."""
    dispatcher = RecordingDispatcher()
    author, agent = await _users(session, dispatcher)
    jobs = RecordingJobDispatcher()
    notifier = RecordingNotifier()
    listener = NotifyAssignedAgent(
        jobs,
        notifier,
        SqlUserRepository(session),
    )

    await listener.handle(
        TicketAssigned(
            ticket_id=42,
            user_id=author.id,
            assigned_to_id=agent.id,
            actor_user_id=author.id,
        ),
    )
    # Self-assignment should not notify self
    await listener.handle(
        TicketAssigned(
            ticket_id=43,
            user_id=author.id,
            assigned_to_id=agent.id,
            actor_user_id=agent.id,
        ),
    )

    assert [item.recipient for item in notifier.notifications] == [
        "grace@example.com",
    ]
    assert "ticket #42" in notifier.notifications[0].message
    assert len(jobs.jobs) == 1
    assigned_job, _ = jobs.jobs[0]
    assert isinstance(assigned_job, SendTicketAssignedEmailJob)
    assert assigned_job.email == "grace@example.com"
    assert assigned_job.ticket_id == 42


async def test_ticket_reply_notifies_participant(
    session: AsyncSession,
) -> None:
    """Notify the other party of public ticket replies but omit notes."""
    dispatcher = RecordingDispatcher()
    author, agent = await _users(session, dispatcher)
    jobs = RecordingJobDispatcher()
    notifier = RecordingNotifier()
    listener = NotifyReplyAuthor(
        jobs,
        notifier,
        SqlThreadRepository(session),
        SqlUserRepository(session),
    )

    # Customer message notifies the agent
    await listener.handle(
        TicketMessageCreated(
            ticket_id=10,
            message_id=1,
            user_id=author.id,
            recipient_id=agent.id,
            is_internal=False,
        ),
    )
    # Internal staff note does not notify
    await listener.handle(
        TicketMessageCreated(
            ticket_id=10,
            message_id=2,
            user_id=agent.id,
            recipient_id=author.id,
            is_internal=True,
        ),
    )
    # Public reply by agent notifies the customer
    await listener.handle(
        TicketMessageCreated(
            ticket_id=10,
            message_id=3,
            user_id=agent.id,
            recipient_id=author.id,
            is_internal=False,
        ),
    )

    assert [item.recipient for item in notifier.notifications] == [
        "grace@example.com",
        "ada@example.com",
    ]
    assert len(jobs.jobs) == 2
    first_job, _ = jobs.jobs[0]
    second_job, _ = jobs.jobs[1]
    assert isinstance(first_job, SendTicketReplyEmailJob)
    assert first_job.email == "grace@example.com"
    assert first_job.ticket_id == 10
    assert isinstance(second_job, SendTicketReplyEmailJob)
    assert second_job.email == "ada@example.com"
    assert second_job.ticket_id == 10


async def test_ticket_status_change_notifies_requester(
    session: AsyncSession,
) -> None:
    """Notify the requester for staff status changes, but not other updates."""
    dispatcher = RecordingDispatcher()
    requester, agent = await _users(session, dispatcher)
    jobs = RecordingJobDispatcher()
    notifier = RecordingNotifier()
    listener = NotifyTicketRequester(
        jobs,
        notifier,
        SqlUserRepository(session),
    )

    await listener.handle(
        TicketUpdated(
            ticket_id=18,
            user_id=requester.id,
            status="resolved",
            actor_user_id=agent.id,
        ),
    )
    await listener.handle(
        TicketUpdated(
            ticket_id=19,
            user_id=requester.id,
            priority="urgent",
            actor_user_id=agent.id,
        ),
    )
    await listener.handle(
        TicketUpdated(
            ticket_id=20,
            user_id=requester.id,
            status="open",
            actor_user_id=requester.id,
        ),
    )

    assert [item.recipient for item in notifier.notifications] == [
        "ada@example.com",
    ]
    assert "ticket #18" in notifier.notifications[0].message
    assert "resolved" in notifier.notifications[0].message
    assert len(jobs.jobs) == 1
    job, _ = jobs.jobs[0]
    assert isinstance(job, SendTicketStatusUpdatedEmailJob)
    assert job.email == "ada@example.com"
    assert job.ticket_id == 18
    assert job.status == "resolved"


async def test_mail_jobs_send_their_messages() -> None:
    """Deliver each notification mail through the mailer."""
    mailer = RecordingMailer()

    await SendReplyPostedEmailJob(
        email="ada@example.com",
        thread_title="Hello",
        thread_id=1,
    ).handle(mailer=mailer)
    await SendRoleChangedEmailJob(
        email="ada@example.com",
        role_name="Admin",
        assigned=True,
    ).handle(mailer=mailer)
    await SendThreadAssignedEmailJob(
        email="grace@example.com",
        thread_title="Refund",
        thread_id=7,
    ).handle(mailer=mailer)
    await SendTicketAssignedEmailJob(
        email="grace@example.com",
        ticket_id=42,
    ).handle(mailer=mailer)
    await SendTicketReplyEmailJob(
        email="ada@example.com",
        ticket_id=42,
    ).handle(mailer=mailer)
    await SendTicketStatusUpdatedEmailJob(
        email="ada@example.com",
        ticket_id=42,
        status="resolved",
    ).handle(mailer=mailer)

    assert [message.to for message in mailer.messages] == [
        "ada@example.com",
        "ada@example.com",
        "grace@example.com",
        "grace@example.com",
        "ada@example.com",
        "ada@example.com",
    ]
    assert "granted to" in mailer.messages[1].subject
    assert "Refund" in mailer.messages[2].subject
    assert "Support ticket #42 assigned" in mailer.messages[3].subject
    assert "New message on support ticket #42" in mailer.messages[4].subject
    assert "Support ticket #42 status updated" in mailer.messages[5].subject
