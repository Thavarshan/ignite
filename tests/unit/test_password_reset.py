"""Tests for password reset tokens, email jobs, and throttling."""

import re
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.actions.request_password_reset import (
    RequestPasswordResetAction,
)
from ignite.app.events import PasswordResetRequested
from ignite.app.exceptions import (
    InvalidPasswordResetTokenError,
    TooManyRequestsError,
)
from ignite.app.jobs.send_password_reset_email import SendPasswordResetEmailJob
from ignite.app.listeners.send_password_reset_email import (
    SendPasswordResetEmail,
)
from ignite.app.mail.message import MailMessage
from ignite.app.services.user import hash_password_reset_token
from tests.unit.fakes import RecordingDispatcher, build_user_service
from tests.unit.fakes.builders import build_yaml_config


class RecordingJobs:
    """Capture dispatched mail jobs."""

    def __init__(self) -> None:
        """Start with no jobs."""
        self.jobs: list[object] = []

    async def dispatch(self, job: object, *, delay: float = 0.0) -> None:
        """Record ``job``."""
        del delay
        self.jobs.append(job)


class RecordingMailer:
    """Capture outgoing messages."""

    def __init__(self) -> None:
        """Start with no messages."""
        self.messages: list[MailMessage] = []

    async def send(self, message: MailMessage) -> None:
        """Record ``message``."""
        self.messages.append(message)


class MemoryRateLimiter:
    """Simple in-memory counter for action-level throttle tests."""

    def __init__(self) -> None:
        """Start with empty counters."""
        self.hits: dict[str, int] = {}

    async def hit(self, key: str, limit: int, window: float) -> bool:
        """Record a hit and return whether it is within the limit."""
        del window
        self.hits[key] = self.hits.get(key, 0) + 1
        return self.hits[key] <= limit

    async def clear(self, key: str) -> None:
        """Forget a counter."""
        self.hits.pop(key, None)


def extract_token(mailer: RecordingMailer) -> str:
    """Return the token in the latest reset email."""
    pattern = r"reset-password\?token=([A-Za-z0-9_-]+)"
    match = re.search(pattern, mailer.messages[-1].body)
    assert match is not None
    return match.group(1)


async def test_password_reset_token_is_hashed_and_single_use(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Store only the token hash and consume it while changing the password."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="old-password",
    )
    token = await users.issue_password_reset_token(user.id)

    assert user.password_reset_token_hash == hash_password_reset_token(token)
    assert user.password_reset_token_hash != token
    assert user.password_reset_expires_at is not None

    await users.complete_password_reset(token=token, password="new-password")

    assert user.password_reset_token_hash is None
    assert user.password_reset_expires_at is None
    assert user.token_version == 1
    assert (
        await users.authenticate(
            email="ada@example.com",
            password="new-password",
        )
    ).id == user.id
    with pytest.raises(InvalidPasswordResetTokenError):
        await users.complete_password_reset(token=token, password="other-pass")


async def test_password_reset_token_expiry_is_enforced(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a token after its expiry timestamp."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="old-password",
    )
    token = await users.issue_password_reset_token(user.id)
    user.password_reset_expires_at = datetime.now(UTC) - timedelta(seconds=1)
    await session.flush()

    with pytest.raises(InvalidPasswordResetTokenError):
        await users.complete_password_reset(
            token=token,
            password="new-password",
        )


async def test_new_password_reset_token_invalidates_the_previous_one(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Only the latest requested reset token remains usable."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="old-password",
    )
    first = await users.issue_password_reset_token(user.id)
    second = await users.issue_password_reset_token(user.id)

    with pytest.raises(InvalidPasswordResetTokenError):
        await users.complete_password_reset(
            token=first,
            password="new-password",
        )
    await users.complete_password_reset(token=second, password="new-password")


async def test_reset_requests_dispatch_only_for_active_accounts(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Unknown emails and accounts awaiting invitations dispatch no reset."""
    users = build_user_service(session, dispatcher)
    await users.create(
        name="Invited",
        email="invited@example.com",
        password="unknown-password",
        invitation_pending=True,
    )
    active = await users.create(
        name="Ada",
        email="ada@example.com",
        password="old-password",
    )

    await users.request_password_reset("missing@example.com")
    await users.request_password_reset("invited@example.com")
    await users.request_password_reset("ada@example.com")

    events = [
        event
        for event in dispatcher.events
        if isinstance(event, PasswordResetRequested)
    ]
    assert [event.user_id for event in events] == [active.id]


async def test_reset_listener_queues_only_the_user_id(
    dispatcher: RecordingDispatcher,
) -> None:
    """Do not put a raw reset token into a queued job payload."""
    jobs = RecordingJobs()
    listener = SendPasswordResetEmail(jobs)  # type: ignore[arg-type]

    await listener.handle(PasswordResetRequested(user_id=17))

    job = jobs.jobs[0]
    assert isinstance(job, SendPasswordResetEmailJob)
    assert job.user_id == 17
    assert "token" not in job.payload()


async def test_reset_email_job_sends_a_working_link(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """The mailed link resets the password and carries a single-use token."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="old-password",
    )
    mailer = RecordingMailer()
    config = build_yaml_config()

    await SendPasswordResetEmailJob(user_id=user.id).handle(
        mailer=mailer,  # type: ignore[arg-type]
        users=users,
        config=config,
    )

    message = mailer.messages[0]
    assert message.to == user.email
    assert "http://localhost:3000/reset-password?token=" in message.body
    token = extract_token(mailer)
    assert user.password_reset_token_hash == hash_password_reset_token(token)
    await users.complete_password_reset(token=token, password="new-password")


async def test_reset_email_job_skips_invitation_pending_accounts(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Do not send reset mail to an account that has not set up a password."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Invited",
        email="invited@example.com",
        password="unknown-password",
        invitation_pending=True,
    )
    mailer = RecordingMailer()

    await SendPasswordResetEmailJob(user_id=user.id).handle(
        mailer=mailer,  # type: ignore[arg-type]
        users=users,
        config=build_yaml_config(),
    )

    assert mailer.messages == []
    assert user.password_reset_token_hash is None


async def test_reset_requests_are_rate_limited_per_normalized_email(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Case and whitespace do not bypass email-based reset throttling."""
    users = build_user_service(session, dispatcher)
    source = build_yaml_config()
    http = dict(source.section("http"))
    throttles = dict(http["throttle"])
    throttles["password_reset"] = {
        "max_attempts": 1,
        "window_seconds": 60,
    }
    http["throttle"] = throttles
    config = build_yaml_config(http=http)
    action = RequestPasswordResetAction(users, MemoryRateLimiter(), config)

    await action.execute(email="ada@example.com")
    with pytest.raises(TooManyRequestsError):
        await action.execute(email=" ADA@example.com ")
