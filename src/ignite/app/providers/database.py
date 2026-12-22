"""Database service provider.

This module implements the database service provider.
"""

from collections.abc import AsyncGenerator, AsyncIterator
from typing import NewType

from dishka import (
    AsyncContainer,
    Provider,
    Scope,
)
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from ignite.app.contracts.database_health import DatabaseHealth
from ignite.app.contracts.rate_limit import (
    RateLimiter,
)
from ignite.app.events import DeferredEventDispatcher
from ignite.app.repositories.database_health import SqlDatabaseHealth
from ignite.app.repositories.rate_limit import SqlRateLimiter
from ignite.app.support.repository import Config
from ignite.database import build_database_url
from ignite.database.factories.channel import ChannelFactory
from ignite.database.factories.permission import PermissionFactory
from ignite.database.factories.reply import ReplyFactory
from ignite.database.factories.role import RoleFactory
from ignite.database.factories.thread import ThreadFactory
from ignite.database.factories.user import UserFactory
from ignite.database.seeders.database_seeder import DatabaseSeeder
from ignite.database.seeders.demo_data import DemoDataSeeder
from ignite.database.seeders.forums import ForumSeeder
from ignite.database.seeders.load_test import LoadTestSeeder
from ignite.database.seeders.rbac import RbacSeeder
from ignite.database.seeders.users import UserSeeder

RateLimitEngine = NewType("RateLimitEngine", AsyncEngine)
"""Engine with its own small pool, used only for rate limit counters."""


class DatabaseServiceProvider(Provider):
    """Binds the database engine and request-scoped sessions.

    The database engine and request-scoped sessions is bound.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(self.engine, scope=Scope.APP)
        self.provide(self.rate_limit_engine, scope=Scope.APP)
        self.provide(self.rate_limiter, scope=Scope.APP)
        self.provide(self.database_health, scope=Scope.APP)
        self.provide(PermissionFactory, scope=Scope.REQUEST)
        self.provide(UserFactory, scope=Scope.REQUEST)
        self.provide(ChannelFactory, scope=Scope.REQUEST)
        self.provide(ThreadFactory, scope=Scope.REQUEST)
        self.provide(ReplyFactory, scope=Scope.REQUEST)
        self.provide(RoleFactory, scope=Scope.REQUEST)
        self.provide(UserSeeder, scope=Scope.REQUEST)
        self.provide(ForumSeeder, scope=Scope.REQUEST)
        self.provide(DemoDataSeeder, scope=Scope.REQUEST)
        self.provide(LoadTestSeeder, scope=Scope.REQUEST)
        self.provide(self.database_seeder, scope=Scope.REQUEST)
        self.provide(RbacSeeder, scope=Scope.REQUEST)
        self.provide(self.session, scope=Scope.REQUEST)

    def database_seeder(
        self,
        config: Config,
        rbac: RbacSeeder,
        demo_data: DemoDataSeeder,
        load_test: LoadTestSeeder,
    ) -> DatabaseSeeder:
        """Compose the default seeder from its ordered components.

        Args:
            config: Application configuration.
            rbac: Built-in RBAC and admin seeder.
            demo_data: Local demo dataset seeder.
            load_test: Large local load-test dataset seeder.

        Returns:
            The application database seeder.
        """
        return DatabaseSeeder(config, rbac, demo_data, load_test)

    def database_health(self, engine: AsyncEngine) -> DatabaseHealth:
        """Build the database health check on the shared engine.

        Args:
            engine: Shared async engine.

        Returns:
            The database health check.
        """
        return SqlDatabaseHealth(engine)

    def engine(self, config: Config) -> AsyncEngine:
        """Create the shared async engine from configuration.

        Args:
            config: Application configuration.

        Returns:
            The shared async engine from configuration.
        """
        name = config.require_str("database.default")
        connection = config.get(f"database.connections.{name}")
        return create_async_engine(
            build_database_url(connection),
            echo=config.get_bool("database.echo"),
            pool_size=int(connection["pool_size"]),
            max_overflow=int(connection["max_overflow"]),
            pool_pre_ping=True,
        )

    async def session(
        self,
        engine: AsyncEngine,
        container: AsyncContainer,
    ) -> AsyncGenerator[AsyncSession, BaseException | None]:
        """Open a request-scoped session, committing only on success.

        The transaction begins at once, so every write in the request belongs
        to it. The container hands the session the exception that ended the
        request, as the value of ``yield``, and a failed request is rolled
        back with its events discarded. Events are delivered only after the
        commit, so listeners never see changes that were rolled back. The
        deferred dispatcher is resolved from the request container at flush
        time rather than injected, since listeners that enqueue jobs depend
        on this session.

        Args:
            engine: Async database engine.
            container: Request-scoped container resolving the deferred events.

        Returns:
            A request-scoped session, committing on success and rolling back
            when the request fails.
        """
        async with AsyncSession(engine, expire_on_commit=False) as session:
            await session.begin()
            try:
                outcome = yield session
            except BaseException:
                await self._abandon(session, container)
                raise
            if isinstance(outcome, BaseException):
                await self._abandon(session, container)
                return
            try:
                await session.commit()
            except Exception:
                await self._abandon(session, container)
                raise
            events = await container.get(DeferredEventDispatcher)
            await events.flush()
            await session.commit()

    @staticmethod
    async def _abandon(
        session: AsyncSession,
        container: AsyncContainer,
    ) -> None:
        """Roll back ``session`` and drop the events its request held.

        The dispatcher is resolved here, not when the session is built,
        because it depends on the session.

        Args:
            session: Session of the failed request.
            container: Request-scoped container resolving the deferred events.
        """
        await session.rollback()
        events = await container.get(DeferredEventDispatcher)
        events.discard()

    async def rate_limit_engine(
        self,
        config: Config,
    ) -> AsyncIterator[RateLimitEngine]:
        """Create the engine that rate limit counters use.

        Counters commit on their own, so they survive a request that fails and
        is rolled back. A separate small pool keeps that from competing with
        requests for connections, which could deadlock a busy server.

        Args:
            config: Application configuration.

        Yields:
            The rate limit engine, disposed when the container closes.
        """
        name = config.require_str("database.default")
        connection = config.get(f"database.connections.{name}")
        engine = create_async_engine(
            build_database_url(connection),
            pool_size=config.require_int("database.rate_limit_pool_size"),
            max_overflow=0,
            pool_pre_ping=True,
        )
        yield RateLimitEngine(engine)
        await engine.dispose()

    def rate_limiter(self, engine: RateLimitEngine) -> RateLimiter:
        """Build the rate limiter on the rate limit engine.

        Args:
            engine: Engine used only for rate limit counters.

        Returns:
            The SQL rate limiter through its contract.
        """
        return SqlRateLimiter(
            async_sessionmaker(engine, expire_on_commit=False)
        )
