"""Shared pytest fixtures.

The suite runs against a real Postgres database named after the configured
application database with a ``_test`` suffix (for example ``ignite_test``),
created on demand and truncated between tests.
"""

# Dishka overloads are partially unknown under strict mode.

import os
import re
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
)

from ignite.app.exceptions.error_handler import default_exception_handlers
from ignite.app.foundation import Application
from ignite.app.foundation.loader import load_config
from ignite.app.http.middleware import default_middleware
from ignite.app.models import (
    Channel,
    FailedJobRecord,
    JobRecord,
    KnowledgeBase,
    RateLimitRecord,
    Reply,
    Thread,
    User,
    WorkflowRunRecord,
)
from ignite.app.providers.database import (
    DatabaseServiceProvider,
    RateLimitEngine,
)
from ignite.app.repositories.user import SqlUserRepository
from ignite.app.support.repository import Config
from ignite.bootstrap import create_container
from ignite.database import Base, build_database_url
from ignite.database.seeders.rbac import RbacSeeder
from ignite.routes import api_router
from tests.unit.fakes import (
    RecordingDispatcher,
    build_permission_service,
    build_role_service,
    build_user_service,
)

# Referencing every model registers them on the metadata.
_REGISTERED_MODELS = (
    Channel,
    FailedJobRecord,
    JobRecord,
    RateLimitRecord,
    Reply,
    Thread,
    User,
    WorkflowRunRecord,
)


def _connection() -> dict[str, Any]:
    """Return the configured default database connection mapping."""
    config = load_config()
    name = str(config.get("database.default", "postgres"))
    return dict(config.get(f"database.connections.{name}"))


def _test_database_name() -> str:
    """Derive the test database name from the configured database."""
    database = str(_connection()["database"])
    return database if database.endswith("_test") else f"{database}_test"


async def _ensure_test_database() -> None:
    """Create the test database if it does not exist yet."""
    test_database = _test_database_name()
    if re.fullmatch(r"[A-Za-z0-9_]+", test_database) is None:
        message = f"Unsafe test database name: {test_database}"
        raise RuntimeError(message)
    maintenance = create_async_engine(
        build_database_url({**_connection(), "database": "postgres"}),
        isolation_level="AUTOCOMMIT",
    )
    async with maintenance.connect() as connection:
        exists = await connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": test_database},
        )
        if not exists:
            await connection.execute(
                text(f'CREATE DATABASE "{test_database}"'),
            )
    await maintenance.dispose()


class TestDatabaseProvider(DatabaseServiceProvider):
    """Override the application database with the shared test engine."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Store the test engine that requests should use."""
        super().__init__()
        self._engine = engine

    def engine(self, config: Config) -> AsyncEngine:
        """Return the shared test engine in place of the configured one.

        Args:
            config: Application configuration, unused by the test engine.

        Returns:
            The shared test engine.
        """
        del config
        return self._engine

    async def rate_limit_engine(
        self,
        config: Config,
    ) -> AsyncIterator[RateLimitEngine]:
        """Yield the shared test engine for rate limit counters too.

        Args:
            config: Application configuration, unused by the test engine.

        Yields:
            The shared test engine, which the suite disposes itself.
        """
        del config
        yield RateLimitEngine(self._engine)


MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / (
    "src/ignite/database/migrations"
)


def _migrate_to_head(connection: Connection) -> None:
    """Apply every Alembic migration to ``connection``.

    The test schema comes from the migrations, so migration drift fails the
    suite instead of being hidden by ``create_all``.

    Args:
        connection: Synchronous connection to the test database.
    """
    alembic_config = AlembicConfig()
    alembic_config.set_main_option("script_location", str(MIGRATIONS_DIR))
    alembic_config.attributes["connection"] = connection
    command.upgrade(alembic_config, "head")


# The suite exercises development-only behaviour, such as the local admin.
os.environ["APP_ENV"] = "local"
os.environ["MAIL_MAILER"] = "resend"


@pytest.fixture(scope="session")
async def engine() -> AsyncIterator[AsyncEngine]:
    """Create the test database engine with a fresh schema."""
    await _ensure_test_database()
    connection = {**_connection(), "database": _test_database_name()}
    engine = create_async_engine(
        build_database_url(connection),
        pool_pre_ping=True,
    )
    async with engine.begin() as connection_:
        await connection_.run_sync(Base.metadata.drop_all)
        await connection_.execute(text("DROP TABLE IF EXISTS alembic_version"))
        await connection_.run_sync(_migrate_to_head)
    yield engine
    await engine.dispose()


@pytest.fixture(autouse=True)
async def _reset_database(engine: AsyncEngine) -> None:
    """Empty every table before each test."""
    tables = ", ".join(sorted(Base.metadata.tables))
    async with engine.begin() as connection:
        await connection.execute(
            text(f"TRUNCATE TABLE {tables} RESTART IDENTITY CASCADE"),
        )


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Provide a session bound to the test database."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session
        await session.rollback()


@pytest.fixture
def jwt_config() -> Config:
    """Provide a deterministic JWT configuration."""
    return Config(
        {
            "app": {"key": "test-secret-test-secret-test-secret"},
            "auth": {
                "default": "api",
                "guards": {
                    "api": {
                        "algorithm": "HS256",
                        "ttl": 3600,
                        "issuer": "ignite",
                    },
                },
            },
        },
    )


async def _seed_rbac(engine: AsyncEngine) -> None:
    """Seed the default RBAC catalog directly on a test session."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        dispatcher = RecordingDispatcher()
        seeder = RbacSeeder(
            config=load_config(),
            users=SqlUserRepository(session),
            user_manager=build_user_service(session, dispatcher),
            role_manager=build_role_service(session, dispatcher),
            permission_manager=build_permission_service(
                session,
                dispatcher,
            ),
        )
        await seeder.run()
        session.add(
            KnowledgeBase(
                id=1,
                name="Support knowledge",
                description=(
                    "Approved content used to ground support answers."
                ),
            ),
        )
        await session.commit()


@pytest.fixture
async def application(engine: AsyncEngine) -> AsyncIterator[FastAPI]:
    """Build the application against the test database."""
    app = (
        Application.configure(create_container)
        .with_routing(api=api_router(), health=("/health", "/up"))
        .with_middleware(default_middleware())
        .with_exceptions(default_exception_handlers())
        .with_providers(TestDatabaseProvider(engine))
        .create()
    )
    await _seed_rbac(engine)
    yield app
    await app.state.container.close()


@pytest.fixture
async def client(
    application: FastAPI,
) -> AsyncIterator[httpx.AsyncClient]:
    """Provide an HTTP client bound to the test application."""
    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        yield client


def pytest_configure(config: pytest.Config) -> None:
    """Pin the environment so tests never read a local ``.env`` file.

    The application-key fallback used by the JWT service is exercised with a
    fixed key.

    Args:
        config: Pytest configuration.
    """
    del config
    os.environ["AUTH_REGISTRATION"] = "open"
    os.environ["APP_KEY"] = (
        "base64:dGVzdC1vbmx5LWFwcC1rZXktZm9yLWlnbml0ZS10ZXN0cw=="
    )
