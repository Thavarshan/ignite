"""Alembic migration environment.

Resolves the database URL from ``config/database.yaml`` and runs the
migrations through an async SQLAlchemy engine.
"""

# Model imports below register metadata for Alembic autogenerate detection.

from __future__ import annotations

import asyncio
from logging.config import fileConfig
from typing import TYPE_CHECKING

from alembic import context
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import create_async_engine

from ignite.app.foundation.loader import load_config
from ignite.app.models import (
    Channel,
    FailedJobRecord,
    JobRecord,
    KnowledgeBase,
    KnowledgeDocument,
    KnowledgeSource,
    Permission,
    RateLimitRecord,
    Reply,
    Role,
    Thread,
    Ticket,
    TicketConversation,
    TicketMessage,
    TicketStatusHistory,
    User,
    UserActivityRecord,
    WorkflowRunRecord,
)
from ignite.database import Base, build_database_url

if TYPE_CHECKING:
    from sqlalchemy.engine import Connection

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Referencing every model registers its table on ``Base.metadata``.
REGISTERED_MODELS = (
    Channel,
    FailedJobRecord,
    JobRecord,
    KnowledgeBase,
    KnowledgeDocument,
    KnowledgeSource,
    Permission,
    RateLimitRecord,
    Reply,
    Role,
    Thread,
    Ticket,
    TicketConversation,
    TicketMessage,
    TicketStatusHistory,
    User,
    UserActivityRecord,
    WorkflowRunRecord,
)
target_metadata = Base.metadata


def get_url() -> str:
    """Return the SQLAlchemy URL for the default connection.

    Returns:
        The SQLAlchemy URL for the default connection.
    """
    settings = load_config()
    name = settings.get("database.default", "postgres")
    connection = settings.get(f"database.connections.{name}")
    return build_database_url(connection)


def run_migrations_offline() -> None:
    """Run migrations without a live database connection.

    Migrations run without a live database connection.
    """
    context.configure(
        url=get_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Run migrations against an established connection.

    Args:
        connection: Database connection mapping.
    """
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations through an async engine.

    Migrations run through an async engine connection.
    """
    engine = create_async_engine(get_url(), poolclass=pool.NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


def run_migrations_online() -> None:
    """Run migrations against the configured database.

    A connection supplied through ``config.attributes["connection"]`` is used
    as is, so callers such as the test suite can migrate their own database.
    Otherwise the configured database is migrated.
    """
    connection: Connection | None = config.attributes.get("connection")
    if connection is not None:
        do_run_migrations(connection)
        return
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
