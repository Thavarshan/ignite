"""Database service provider.

This module implements the database service provider.
"""

from collections.abc import AsyncGenerator

from dishka import (
    AsyncContainer,
    Provider,
    Scope,
)
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
)

from ignite.app.contracts.database_health import DatabaseHealth
from ignite.app.contracts.rate_limit import (
    RateLimiter,
)
from ignite.app.events import DeferredEventDispatcher
from ignite.app.repositories.database_health import SqlDatabaseHealth
from ignite.app.repositories.rate_limit import SqlRateLimitRepository
from ignite.app.support.repository import Config
from ignite.database import build_database_url
from ignite.database.factories.channel import ChannelFactory
from ignite.database.factories.permission import PermissionFactory
from ignite.database.factories.reply import ReplyFactory
from ignite.database.factories.role import RoleFactory
from ignite.database.factories.thread import ThreadFactory
from ignite.database.factories.user import UserFactory
from ignite.database.seeders.database_seeder import DatabaseSeeder
from ignite.database.seeders.forums import ForumSeeder
from ignite.database.seeders.rbac import RbacSeeder
from ignite.database.seeders.users import UserSeeder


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
        self.provide(self.database_health, scope=Scope.APP)
        self.provide(PermissionFactory, scope=Scope.REQUEST)
        self.provide(UserFactory, scope=Scope.REQUEST)
        self.provide(ChannelFactory, scope=Scope.REQUEST)
        self.provide(ThreadFactory, scope=Scope.REQUEST)
        self.provide(ReplyFactory, scope=Scope.REQUEST)
        self.provide(RoleFactory, scope=Scope.REQUEST)
        self.provide(UserSeeder, scope=Scope.REQUEST)
        self.provide(ForumSeeder, scope=Scope.REQUEST)
        self.provide(DatabaseSeeder, scope=Scope.REQUEST)
        self.provide(RbacSeeder, scope=Scope.REQUEST)
        self.provide(SqlRateLimitRepository, scope=Scope.REQUEST)
        self.provide(self.rate_limiter, scope=Scope.REQUEST)
        self.provide(self.session, scope=Scope.REQUEST)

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
    ) -> AsyncGenerator[AsyncSession, None]:
        """Open a request-scoped session, committing on success.

        Events are delivered only after the commit, so listeners never see
        changes that were rolled back. The deferred dispatcher is resolved
        from the request container at flush time rather than injected, since
        listeners that enqueue jobs depend on this session.

        Args:
            engine: Async database engine.
            container: Request-scoped container resolving the deferred events.

        Returns:
            A request-scoped session, committing on success.
        """
        async with AsyncSession(engine, expire_on_commit=False) as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            events = await container.get(DeferredEventDispatcher)
            await events.flush()
            await session.commit()

    def rate_limiter(
        self,
        repository: SqlRateLimitRepository,
    ) -> RateLimiter:
        """Expose the SQL rate limiter through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL rate limiter through its contract.
        """
        return repository
