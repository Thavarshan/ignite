"""Tests for invitations and password setup links."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.events import UserInvited, UserUpdated
from ignite.app.exceptions import (
    InvalidSetupTokenError,
    InvitationNotPendingError,
)
from ignite.app.listeners.send_invitation_email import SendInvitationEmail
from ignite.app.services.user import hash_setup_token
from ignite.app.support.repository import Config
from tests.unit.fakes import (
    RecordingDispatcher,
    build_auth_service,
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


class StubConfig:
    """Serve the web address the invitation link is built from."""

    def require_str(self, key: str) -> str:
        """Return the web address for ``app.web_url``."""
        assert key == "app.web_url"
        return "http://web.test/"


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


async def test_invite_user_issues_a_token_and_dispatches_the_event(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Inviting a user stores a hashed token and records the invitation."""
    auth = build_auth_service(session, jwt_config, dispatcher)

    user = await auth.invite_user(name="Ada", email="ada@example.com")

    invitation = next(
        e for e in dispatcher.events if isinstance(e, UserInvited)
    )
    assert invitation.user_id == user.id
    assert user.setup_token_hash == hash_setup_token(invitation.token)


async def test_invitation_listener_queues_the_link(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """The listener queues an invitation that links to the set-password page."""
    jobs = RecordingJobs()
    listener = SendInvitationEmail(jobs, StubConfig())  # type: ignore[arg-type]

    await listener.handle(
        UserInvited(
            user_id=1, name="Ada", email="ada@example.com", token="abc"
        ),
    )

    job = jobs.jobs[0]
    assert job.link == "http://web.test/set-password?token=abc"  # type: ignore[attr-defined]
    assert job.email == "ada@example.com"  # type: ignore[attr-defined]


async def test_resending_invalidates_the_previous_link(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Only the newest invitation link sets a password."""
    auth = build_auth_service(session, jwt_config, dispatcher)
    user = await auth.invite_user(name="Ada", email="ada@example.com")
    first = next(e for e in dispatcher.events if isinstance(e, UserInvited))

    await auth.resend_invitation(user)

    second = [e for e in dispatcher.events if isinstance(e, UserInvited)][-1]
    assert second.token != first.token
    users = build_user_service(session, dispatcher)
    with pytest.raises(InvalidSetupTokenError):
        await users.complete_setup(
            token=first.token, password="chosen-password"
        )
    await users.complete_setup(token=second.token, password="chosen-password")


async def test_resending_is_refused_once_the_password_is_set(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """A resent invitation cannot be used to reset an active password."""
    auth = build_auth_service(session, jwt_config, dispatcher)
    user = await auth.invite_user(name="Ada", email="ada@example.com")
    token = next(
        e for e in dispatcher.events if isinstance(e, UserInvited)
    ).token
    await build_user_service(session, dispatcher).complete_setup(
        token=token,
        password="chosen-password",
    )

    assert not user.invitation_pending
    with pytest.raises(InvitationNotPendingError):
        await auth.resend_invitation(user)
