"""Tests for invitations and password setup links."""

import re
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.events import UserInvited, UserUpdated
from ignite.app.exceptions import (
    InvalidSetupTokenError,
    InvitationNotPendingError,
)
from ignite.app.jobs.send_invitation_email import SendInvitationEmailJob
from ignite.app.listeners.send_invitation_email import SendInvitationEmail
from ignite.app.mail.message import MailMessage
from ignite.app.services.user import hash_setup_token
from ignite.app.support.repository import Config
from tests.unit.fakes import (
    RecordingDispatcher,
    build_invitation_service,
    build_user_service,
)


class RecordingJobs:
    """Capture dispatched jobs."""

    def __init__(self) -> None:
        """Start with no jobs."""
        self.jobs: list[object] = []

    async def dispatch(self, job: object, *, delay: float = 0.0) -> None:
        """Record ``job``."""
        del delay
        self.jobs.append(job)


LINK_CONFIG = Config({"app": {"web_url": "http://web.test/"}})
LINK_PATTERN = re.compile(r"set-password\?token=([A-Za-z0-9_-]+)")


class RecordingMailer:
    """Capture sent mail messages."""

    def __init__(self) -> None:
        """Start with no messages."""
        self.messages: list[MailMessage] = []

    async def send(self, message: MailMessage) -> None:
        """Record ``message``."""
        self.messages.append(message)


async def run_invitation_job(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
    user_id: int,
    mailer: RecordingMailer,
) -> None:
    """Run the invitation job for ``user_id`` with the given mailer."""
    await SendInvitationEmailJob(user_id=user_id).handle(
        mailer=mailer,
        users=build_user_service(session, dispatcher),
        config=LINK_CONFIG,
    )


def token_in(mailer: RecordingMailer) -> str:
    """Return the setup token from the newest invitation sent."""
    match = LINK_PATTERN.search(mailer.messages[-1].body)
    assert match is not None
    return match.group(1)


async def test_invited_user_sets_a_password_with_the_link(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """A setup token sets the password the user chooses."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="unknown-password",
    )
    token = await users.issue_setup_token(user.id)

    await users.complete_setup(token=token, password="chosen-password")

    assert not any(isinstance(e, UserUpdated) for e in dispatcher.events)
    signed_in = await users.authenticate(
        email="ada@example.com",
        password="chosen-password",
    )
    assert signed_in.id == user.id


async def test_setup_token_is_stored_only_as_a_hash(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """The database holds the hash, never the raw token."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="unknown-password",
    )

    token = await users.issue_setup_token(user.id)

    assert user.setup_token_hash == hash_setup_token(token)
    assert user.setup_token_hash != token
    assert user.setup_token_expires_at is not None


async def test_setup_token_works_once(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """A used setup token cannot set another password."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="unknown-password",
    )
    token = await users.issue_setup_token(user.id)
    await users.complete_setup(token=token, password="chosen-password")

    with pytest.raises(InvalidSetupTokenError):
        await users.complete_setup(token=token, password="other-password")


async def test_unknown_setup_token_is_rejected(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """A token that was never issued is refused."""
    users = build_user_service(session, dispatcher)

    with pytest.raises(InvalidSetupTokenError):
        await users.complete_setup(token="never-issued", password="password1")


async def test_expired_setup_token_is_rejected(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """A token past its expiry is refused."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="unknown-password",
    )
    token = await users.issue_setup_token(user.id)
    user.setup_token_expires_at = datetime.now(UTC) - timedelta(seconds=1)
    await session.flush()

    with pytest.raises(InvalidSetupTokenError):
        await users.complete_setup(token=token, password="chosen-password")


async def test_invite_user_marks_the_invitation_pending(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Inviting a user records the pending invitation without a token."""
    invitations = build_invitation_service(session, dispatcher)

    user = await invitations.invite_user(name="Ada", email="ada@example.com")

    invitation = next(
        e for e in dispatcher.events if isinstance(e, UserInvited)
    )
    assert invitation.user_id == user.id
    assert user.invitation_pending
    assert user.setup_token_hash is None


async def test_invitation_listener_queues_the_user(
    dispatcher: RecordingDispatcher,
) -> None:
    """The listener queues the invitation by user, not by link."""
    jobs = RecordingJobs()
    listener = SendInvitationEmail(jobs)  # type: ignore[arg-type]

    await listener.handle(
        UserInvited(user_id=1, name="Ada", email="ada@example.com"),
    )

    job = jobs.jobs[0]
    assert isinstance(job, SendInvitationEmailJob)
    assert job.user_id == 1
    assert "link" not in job.payload()


async def test_invitation_job_sends_a_working_link(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """The job issues the setup token and mails a link that sets a password."""
    invitations = build_invitation_service(session, dispatcher)
    user = await invitations.invite_user(name="Ada", email="ada@example.com")
    mailer = RecordingMailer()

    await run_invitation_job(session, dispatcher, user.id, mailer)

    assert mailer.messages[0].to == "ada@example.com"
    assert "http://web.test/set-password?token=" in mailer.messages[0].body
    await build_user_service(session, dispatcher).complete_setup(
        token=token_in(mailer),
        password="chosen-password",
    )


async def test_resending_invalidates_the_previous_link(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Only the newest invitation link sets a password."""
    invitations = build_invitation_service(session, dispatcher)
    user = await invitations.invite_user(name="Ada", email="ada@example.com")
    mailer = RecordingMailer()
    await run_invitation_job(session, dispatcher, user.id, mailer)
    first = token_in(mailer)

    await invitations.resend_invitation(user)
    await run_invitation_job(session, dispatcher, user.id, mailer)
    second = token_in(mailer)

    assert second != first
    users = build_user_service(session, dispatcher)
    with pytest.raises(InvalidSetupTokenError):
        await users.complete_setup(token=first, password="chosen-password")
    await users.complete_setup(token=second, password="chosen-password")


async def test_resending_is_refused_once_the_password_is_set(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """A resent invitation cannot be used to reset an active password."""
    invitations = build_invitation_service(session, dispatcher)
    user = await invitations.invite_user(name="Ada", email="ada@example.com")
    mailer = RecordingMailer()
    await run_invitation_job(session, dispatcher, user.id, mailer)
    await build_user_service(session, dispatcher).complete_setup(
        token=token_in(mailer),
        password="chosen-password",
    )

    assert not user.invitation_pending
    with pytest.raises(InvitationNotPendingError):
        await invitations.resend_invitation(user)


async def test_job_skips_users_who_already_set_a_password(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """A queued invitation sends nothing once the password is set."""
    invitations = build_invitation_service(session, dispatcher)
    user = await invitations.invite_user(name="Ada", email="ada@example.com")
    mailer = RecordingMailer()
    await run_invitation_job(session, dispatcher, user.id, mailer)
    await build_user_service(session, dispatcher).complete_setup(
        token=token_in(mailer),
        password="chosen-password",
    )

    await run_invitation_job(session, dispatcher, user.id, mailer)

    assert len(mailer.messages) == 1
