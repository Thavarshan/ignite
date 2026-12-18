"""Tests for service providers."""

# White-box provider tests assert configured internal wiring.

from typing import TYPE_CHECKING, cast

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from ignite.app.ai import LangChainChatModelFactory
from ignite.app.auth.jwt import JwtService
from ignite.app.broadcasting import LogBroadcaster
from ignite.app.contracts import (
    Authenticator,
    Broadcaster,
    ChannelManager,
    ChatModelFactory,
    EventDispatcher,
    Hasher,
    JobDispatcher,
    Mailer,
    Notifier,
    RateLimiter,
    ReplyManager,
    ThreadManager,
    TokenService,
    UserManager,
    UserRepository,
    WorkflowManager,
    WorkflowRunner,
    WorkflowRunRepository,
)
from ignite.app.events import (
    ChannelCreated,
    DeferredEventDispatcher,
    RoleAssigned,
    SyncEventDispatcher,
    UserAuthenticated,
    UserInvited,
    UserRegistered,
)
from ignite.app.foundation.loader import load_config
from ignite.app.listeners import (
    NotifyAccountChange,
    SendAccountDeletedEmail,
    SendAccountUpdatedEmail,
    SendWelcomeEmail,
)
from ignite.app.mail import MailMessage
from ignite.app.mail.drivers import LogMailer, ResendMailer
from ignite.app.models.user import User
from ignite.app.notifications import LogNotifier
from ignite.app.providers.app import AppServiceProvider
from ignite.app.providers.auth import AuthServiceProvider
from ignite.app.providers.broadcasting import BroadcastingServiceProvider
from ignite.app.providers.database import DatabaseServiceProvider
from ignite.app.providers.events import EventServiceProvider
from ignite.app.providers.mail import MailServiceProvider
from ignite.app.providers.notifications import NotificationServiceProvider
from ignite.app.providers.queue import QueueServiceProvider
from ignite.app.queue.database_queue import DatabaseQueue
from ignite.app.queue.dispatcher import QueueDispatcher
from ignite.app.queue.job_repository import JobRepository
from ignite.app.queue.worker import QueueWorker
from ignite.app.repositories.rate_limit import SqlRateLimitRepository
from ignite.app.repositories.role import SqlRoleRepository
from ignite.app.repositories.thread import SqlThreadRepository
from ignite.app.repositories.user import SqlUserRepository
from ignite.app.repositories.workflow_run import SqlWorkflowRunRepository
from ignite.app.services.auth import AuthService
from ignite.app.services.channel import ChannelService
from ignite.app.services.reply import ReplyService
from ignite.app.services.thread import ThreadService
from ignite.app.services.user import UserService
from ignite.app.services.workflow import WorkflowService
from ignite.app.support.hashing import BcryptHasher
from ignite.app.support.repository import Config
from ignite.bootstrap import create_container
from ignite.database.factories.user import UserFactory
from ignite.database.seeders.database_seeder import DatabaseSeeder
from tests.unit.fakes import (
    RecordingBroadcaster,
    RecordingDispatcher,
    RecordingJobDispatcher,
    RecordingNotifier,
    build_auth_service,
    build_user_service,
)

if TYPE_CHECKING:
    from dishka import AsyncContainer


def test_app_provider_returns_hasher() -> None:
    """Provide a working password hasher."""
    hasher = AppServiceProvider().hasher()

    assert isinstance(hasher, BcryptHasher)
    assert hasher.verify("secret", hasher.hash("secret"))


async def test_app_provider_exposes_contracts(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Expose concrete implementations through their contracts."""
    provider = AppServiceProvider()
    repository = SqlUserRepository(session)
    service = build_user_service(session, dispatcher)

    assert provider.user_repository(repository) is repository
    assert isinstance(provider.user_repository(repository), UserRepository)
    assert provider.user_manager(service) is service
    assert isinstance(provider.user_manager(service), UserManager)


async def test_database_provider_builds_engine() -> None:
    """Build an async engine from the YAML configuration."""
    provider = DatabaseServiceProvider()

    engine = provider.engine(load_config())

    try:
        assert engine.url.drivername == "postgresql+psycopg"
    finally:
        await engine.dispose()


class _RequestContainer:
    """Container double resolving every request to one deferred dispatcher."""

    def __init__(self) -> None:
        """Hold the deferred dispatcher returned for every lookup."""
        self.events = DeferredEventDispatcher(SyncEventDispatcher({}))

    async def get(self, _contract: type[object]) -> DeferredEventDispatcher:
        """Return the deferred dispatcher."""
        return self.events


async def test_database_session_commits(engine: AsyncEngine) -> None:
    """Commit the session after a successful request."""
    provider = DatabaseServiceProvider()
    generator = provider.session(
        engine, cast("AsyncContainer", _RequestContainer())
    )
    session = await anext(generator)
    user = User(
        id=100,
        name="Ada",
        username="ada",
        email="ada@example.com",
        password="hash",
    )
    session.add(user)

    with pytest.raises(StopAsyncIteration):
        await anext(generator)

    async with AsyncSession(engine) as check:
        assert await check.get(User, 100) is not None


async def test_database_session_rolls_back(engine: AsyncEngine) -> None:
    """Roll back the session when the request fails."""
    provider = DatabaseServiceProvider()
    generator = provider.session(
        engine, cast("AsyncContainer", _RequestContainer())
    )
    session = await anext(generator)
    session.add(
        User(
            id=101,
            name="Grace",
            username="grace",
            email="grace@example.com",
            password="hash",
        ),
    )

    with pytest.raises(RuntimeError):
        await generator.athrow(RuntimeError("boom"))

    async with AsyncSession(engine) as check:
        assert await check.get(User, 101) is None


async def test_auth_provider_exposes_contracts(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Expose JWT and auth services through their contracts."""
    provider = AuthServiceProvider()
    config = load_config()
    jwt = JwtService(config)
    auth = build_auth_service(session, config, dispatcher)

    assert provider.token_service(jwt) is jwt
    assert isinstance(provider.token_service(jwt), TokenService)
    assert provider.authenticator(auth) is auth
    assert isinstance(provider.authenticator(auth), Authenticator)


def test_transport_providers_return_defaults() -> None:
    """Provide the default mail, notification and broadcast transports."""
    config = load_config()

    mailer = MailServiceProvider().mailer(config)
    notifier = NotificationServiceProvider().notifier()
    broadcaster = BroadcastingServiceProvider().broadcaster()

    assert isinstance(mailer, ResendMailer)
    assert isinstance(mailer, Mailer)
    assert isinstance(notifier, LogNotifier)
    assert isinstance(notifier, Notifier)
    assert isinstance(broadcaster, LogBroadcaster)
    assert isinstance(broadcaster, Broadcaster)


def test_mail_provider_can_use_the_log_mailer() -> None:
    """Allow logging mail delivery when configured."""
    provider = MailServiceProvider()

    mailer = provider.mailer(Config({"mail": {"default": "log"}}))

    assert isinstance(mailer, LogMailer)


async def test_mail_provider_reads_resend_environment_overrides(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve Resend credentials from the environment."""
    monkeypatch.setenv("RESEND_API_KEY", "env-key")
    monkeypatch.setenv("MAIL_FROM", "Env <env@example.com>")
    load_config.cache_clear()

    try:
        mailer = MailServiceProvider().mailer(load_config())
    finally:
        load_config.cache_clear()

    assert isinstance(mailer, ResendMailer)
    sent: list[tuple[dict[str, object], dict[str, str]]] = []

    async def record(
        _mailer: ResendMailer,
        payload: dict[str, object],
        headers: dict[str, str],
    ) -> httpx.Response:
        sent.append((payload, headers))
        return httpx.Response(200, request=httpx.Request("POST", "https://x"))

    monkeypatch.setattr(ResendMailer, "_post", record)
    await mailer.send(MailMessage(to="to@example.com", subject="s", body="b"))

    payload, headers = sent[0]
    assert headers["Authorization"] == "Bearer env-key"
    assert payload["from"] == "Env <env@example.com>"


async def test_event_provider_wires_listeners(
    session: AsyncSession,
) -> None:
    """Dispatch events to the configured listeners."""
    provider = EventServiceProvider()
    jobs = RecordingJobDispatcher()
    notifier = RecordingNotifier()
    broadcaster = RecordingBroadcaster()
    notifications = provider.notification_listeners(
        jobs,
        notifier,
        SqlThreadRepository(session),
        SqlUserRepository(session),
        SqlRoleRepository(session),
    )
    dispatcher = provider.sync_dispatcher(
        SendWelcomeEmail(jobs),
        SendAccountUpdatedEmail(jobs),
        SendAccountDeletedEmail(jobs),
        NotifyAccountChange(notifier),
        notifications,
        broadcaster,
    )

    assert isinstance(dispatcher, EventDispatcher)
    assert isinstance(dispatcher, SyncEventDispatcher)

    await dispatcher.dispatch(
        UserRegistered(user_id=1, name="Ada", email="ada@example.com"),
    )

    assert len(jobs.jobs) == 1
    assert len(notifier.notifications) == 1
    assert len(broadcaster.broadcasts) == 1

    await dispatcher.dispatch(
        UserAuthenticated(user_id=1, email="ada@example.com"),
    )

    assert len(jobs.jobs) == 1
    assert len(notifier.notifications) == 1
    assert len(broadcaster.broadcasts) == 1

    channel = ChannelCreated(
        channel_id=1,
        name="General",
        slug="general",
        user_id=1,
    )
    await dispatcher.dispatch(channel)
    await dispatcher.dispatch(RoleAssigned(user_id=1, role_id=2))

    assert ("channels", channel) in broadcaster.broadcasts
    assert len(broadcaster.broadcasts) == 2

    await dispatcher.dispatch(
        UserInvited(user_id=2, name="Grace", email="grace@example.com"),
    )

    assert len(jobs.jobs) == 2


async def test_container_resolves_contracts() -> None:
    """Resolve every contract through the application container."""
    container = create_container()
    try:
        async with container() as request_container:
            assert isinstance(
                await request_container.get(UserRepository),
                SqlUserRepository,
            )
            assert isinstance(
                await request_container.get(UserManager),
                UserService,
            )
            assert isinstance(
                await request_container.get(ChannelManager),
                ChannelService,
            )
            assert isinstance(
                await request_container.get(ThreadManager),
                ThreadService,
            )
            assert isinstance(
                await request_container.get(ReplyManager),
                ReplyService,
            )
            assert isinstance(
                await request_container.get(Authenticator),
                AuthService,
            )
            assert isinstance(
                await request_container.get(TokenService),
                JwtService,
            )
            assert isinstance(
                await request_container.get(EventDispatcher),
                DeferredEventDispatcher,
            )
            assert isinstance(
                await request_container.get(JobDispatcher),
                QueueDispatcher,
            )
            assert isinstance(await request_container.get(Mailer), ResendMailer)
            assert isinstance(
                await request_container.get(Notifier),
                LogNotifier,
            )
            assert isinstance(
                await request_container.get(Broadcaster),
                LogBroadcaster,
            )
            assert isinstance(
                await request_container.get(ChatModelFactory),
                LangChainChatModelFactory,
            )
            assert isinstance(
                await request_container.get(WorkflowService),
                WorkflowService,
            )
            assert isinstance(
                await request_container.get(WorkflowRunRepository),
                SqlWorkflowRunRepository,
            )
            assert isinstance(
                await request_container.get(WorkflowRunner),
                WorkflowService,
            )
            assert isinstance(
                await request_container.get(WorkflowManager),
                WorkflowService,
            )
            assert isinstance(
                await request_container.get(RateLimiter),
                SqlRateLimitRepository,
            )
    finally:
        await container.close()


async def test_container_token_service_matches_protocol() -> None:
    """Call the resolved token service using the contract's keyword name."""
    container = create_container()
    try:
        async with container() as request_container:
            tokens = await request_container.get(TokenService)

            token, expires_in = tokens.encode(user_id=42)

            assert expires_in == 3600
            assert tokens.decode(token)["sub"] == "42"
    finally:
        await container.close()


def test_config_type_is_reusable() -> None:
    """Expose the configuration type used by providers."""
    assert isinstance(load_config(), Config)


async def test_container_resolves_database_seeder() -> None:
    """Resolve the seeder graph, including the hasher dependency."""
    container = create_container()
    try:
        async with container() as request_container:
            seeder = await request_container.get(DatabaseSeeder)
            factory = await request_container.get(UserFactory)

            assert isinstance(seeder, DatabaseSeeder)
            assert isinstance(factory, UserFactory)
            assert isinstance(factory.hasher, Hasher)
    finally:
        await container.close()


def test_queue_provider_builds_queue(engine: AsyncEngine) -> None:
    """Create the worker-side queue from the engine."""
    provider = QueueServiceProvider()

    queue = provider.queue(
        engine,
        Config({"queue": {"retry_after": 15}}),
    )

    assert isinstance(queue, DatabaseQueue)
    assert queue.retry_after == 15


def test_queue_provider_builds_worker(engine: AsyncEngine) -> None:
    """Create the worker from the queue and configuration."""
    provider = QueueServiceProvider()
    queue = provider.queue(engine, Config({"queue": {"retry_after": 300}}))

    worker = provider.worker(
        queue,
        cast("AsyncContainer", object()),
        Config(
            {
                "queue": {
                    "concurrency": 2,
                    "poll_interval": 0.1,
                    "gc_every_jobs": 100,
                },
            },
        ),
    )

    assert isinstance(worker, QueueWorker)


def test_queue_provider_builds_dispatcher(session: AsyncSession) -> None:
    """Expose the repository through the dispatcher contract."""
    provider = QueueServiceProvider()

    dispatcher = provider.job_dispatcher(JobRepository(session))

    assert isinstance(dispatcher, QueueDispatcher)
    assert isinstance(dispatcher, JobDispatcher)
