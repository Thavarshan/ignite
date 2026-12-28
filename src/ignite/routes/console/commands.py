"""Console commands.

This module implements the named console commands.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from ignite.app.foundation.loader import ENV_FILE, load_config
from ignite.app.support.key import generate_key, write_app_key
from ignite.app.support.repository import Config
from ignite.database import migrations

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator
    from uuid import UUID

    from alembic.config import Config as AlembicConfig
    from dishka import AsyncContainer


@asynccontextmanager
async def console_container() -> AsyncGenerator[AsyncContainer, None]:
    """Open the application container for a console command.

    The container is closed when the command finishes, even on failure.
    """
    from ignite.bootstrap import create_container

    container = create_container()
    try:
        yield container
    finally:
        await container.close()


def about() -> None:
    """Print basic application information.

    The configured application name and environment are printed.
    """
    config = load_config()
    name = config.get("app.name", "Ignite")
    environment = config.get("app.env", "production")
    print(f"{name} ({environment})")


def key_generate() -> None:
    """Generate and store a new application key.

    The and store a new application key is generated.
    """
    write_app_key(
        ENV_FILE,
        generate_key(),
        example=ENV_FILE.parent / ".env.example",
    )
    print(f"Application key set successfully in {ENV_FILE}.")


def migrate() -> None:
    """Run all pending database migrations.

    The all pending database migrations is run.
    """
    from alembic import command

    command.upgrade(alembic_config(), "head")


def migrate_rollback() -> None:
    """Roll back the most recent database migration.

    The most recent database migration is rolled back.
    """
    from alembic import command

    command.downgrade(alembic_config(), "-1")


def migrate_refresh() -> None:
    """Rebuild the local database schema from all migrations.

    All migration-managed data is erased before the schema is recreated.
    """
    from alembic import command

    if load_config().require_str("app.env") != "local":
        message = (
            "Migration refresh is destructive and only available with "
            "APP_ENV=local."
        )
        raise RuntimeError(message)
    config = alembic_config()
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    print("Database migrations refreshed successfully.")


def seed() -> None:
    """Seed the full local dataset, including load-test records.

    The database is seeded with demo and load-test records.
    """
    asyncio.run(seed_database())
    print("Database and load-test seeding completed successfully.")


def seed_demo() -> None:
    """Seed only the small local demo dataset.

    This path deliberately excludes the high-volume load-test data.
    """
    asyncio.run(seed_demo_database())
    print("Demo database seeding completed successfully.")


async def seed_database() -> None:
    """Run the database seeder inside a request scope.

    Seeders run in a request scope so they resolve the same services as HTTP.
    """
    from ignite.database.seeders.database_seeder import DatabaseSeeder

    async with console_container() as container, container() as request:
        seeder = await request.get(DatabaseSeeder)
        await seeder.run()


async def seed_demo_database() -> None:
    """Seed demo fixtures without the large load-test dataset.

    Only local development environments may create shared-password accounts.
    """
    from ignite.database.seeders.demo_data import DemoDataSeeder
    from ignite.database.seeders.rbac import RbacSeeder

    async with console_container() as container, container() as request:
        config = await request.get(Config)
        if config.require_str("app.env") != "local":
            message = (
                "Demo database seeding is available only with APP_ENV=local."
            )
            raise SystemExit(message)
        rbac = await request.get(RbacSeeder)
        await rbac.run()
        demo = await request.get(DemoDataSeeder)
        await demo.run()


def rbac_seed() -> None:
    """Seed default RBAC roles, permissions and the admin account.

    The default RBAC roles, permissions and admin account are seeded.
    """
    asyncio.run(seed_rbac())
    print("RBAC seeding completed successfully.")


async def seed_rbac() -> None:
    """Run the RBAC seeder inside a request scope.

    Seeders run in a request scope so they resolve the same services as HTTP.
    """
    from ignite.database.seeders.rbac import RbacSeeder

    async with console_container() as container, container() as request:
        seeder = await request.get(RbacSeeder)
        await seeder.run()


def ai_prune() -> None:
    """Delete workflow records beyond the configured AI retention window.

    The command reports the number of deleted records.
    """
    removed = asyncio.run(prune_ai_data())
    print(f"Deleted {removed} expired AI workflow records.")


async def prune_ai_data() -> int:
    """Prune persisted AI records in a request-scoped transaction.

    Returns:
        The number of deleted workflow records.
    """
    from ignite.app.ai.security.ai_safety import AiSafety
    from ignite.app.contracts.workflow_run_repository import (
        WorkflowRunRepository,
    )

    async with console_container() as container, container() as request:
        config = await request.get(Config)
        repository = await request.get(WorkflowRunRepository)
        return int(
            await repository.prune_older_than(
                AiSafety(config).retention_days,
            ),
        )


def alembic_config() -> AlembicConfig:
    """Build the Alembic configuration for the packaged migrations.

    The configuration is built in code, so it works from an installed wheel,
    which does not ship the repository's ``alembic.ini``.

    Returns:
        Alembic configuration pointing at the packaged migrations.
    """
    from alembic.config import Config

    config = Config()
    config.set_main_option(
        "script_location",
        str(Path(migrations.__file__).resolve().parent),
    )
    return config


def queue_work(
    *,
    queue: str | None = None,
    concurrency: int | None = None,
    once: bool = False,
) -> None:
    """Run the queue worker until interrupted or once.

    Args:
        queue: Name of the queue.
        concurrency: Maximum number of concurrent executions.
        once: Whether to process a single item before returning.
    """
    asyncio.run(
        work_queue(
            queue=queue,
            concurrency=concurrency,
            once=once,
        ),
    )


async def work_queue(
    *,
    queue: str | None,
    concurrency: int | None,
    once: bool,
) -> None:
    """Resolve the worker from the container and process jobs.

    The worker runs until interrupted, or processes a single item when ``once``.
    """
    from ignite.app.queue.worker import QueueWorker

    async with console_container() as container:
        config = await container.get(Config)
        queues = (
            (queue,)
            if queue is not None
            else tuple(
                str(name) for name in config.require("queue.default_queues")
            )
        )
        worker = await container.get(QueueWorker)
        await worker.work(
            queues=queues,
            concurrency=concurrency,
            once=once,
        )


def queue_status() -> None:
    """Print the number of waiting jobs.

    The number of waiting jobs is printed.
    """
    asyncio.run(report_queue_status())


async def report_queue_status() -> None:
    """Read the queue size from the container.

    Pending and failed job counts are printed.
    """
    from ignite.app.queue.drivers import DatabaseQueue

    async with console_container() as container:
        queue = await container.get(DatabaseQueue)
        print(f"Pending jobs: {await queue.size()}")
        print(f"Failed jobs: {await queue.failed_size()}")


def queue_clear() -> None:
    """Remove every waiting job.

    Every waiting job is removed.
    """
    asyncio.run(clear_queue())


async def clear_queue() -> None:
    """Clear the queue from the container.

    The number of removed jobs is printed.
    """
    from ignite.app.queue.drivers import DatabaseQueue

    async with console_container() as container:
        queue = await container.get(DatabaseQueue)
        removed = await queue.clear()
        print(f"Removed {removed} job(s).")


def throttle_clear() -> None:
    """Reset every request rate limit counter.

    Counters are kept in the database, so clearing the cache does not reset
    them. Locked-out clients can try again straight away.
    """
    asyncio.run(clear_throttle())


async def clear_throttle() -> None:
    """Clear the rate limit counters from the container.

    The number of removed counters is printed.
    """
    from sqlalchemy import delete
    from sqlalchemy.ext.asyncio import AsyncEngine

    from ignite.app.models.rate_limit import RateLimitRecord

    async with console_container() as container:
        engine = await container.get(AsyncEngine)
        async with engine.begin() as connection:
            result = await connection.execute(delete(RateLimitRecord))
        print(f"Cleared {result.rowcount} rate limit counter(s).")


def outbox_relay() -> None:
    """Deliver domain events that were stored but never delivered.

    The queue worker does this on an interval; the command runs one pass, for
    example after an outage. Events younger than the grace period are left to
    the request that stored them.
    """
    asyncio.run(_outbox_relay())


async def _outbox_relay() -> None:
    """Run one relay pass and print how many events were delivered."""
    from ignite.app.events import OutboxRelay

    async with console_container() as container, container() as request:
        relay = await request.get(OutboxRelay)
        delivered = await relay.relay()
    print(f"Delivered {delivered} event(s).")


def retry_failed_jobs(*, job_id: UUID | None, queue: str | None) -> None:
    """Requeue failed jobs, optionally one job or one queue.

    Args:
        job_id: Identifier of one failed job; every failed job when omitted.
        queue: Name of the queue; every queue when omitted.
    """
    asyncio.run(_retry_failed_jobs(job_id=job_id, queue=queue))


async def _retry_failed_jobs(*, job_id: UUID | None, queue: str | None) -> None:
    """Move the selected failed jobs back to their queues.

    The number of requeued jobs is printed.
    """
    from ignite.app.queue.drivers import DatabaseQueue

    async with console_container() as container:
        store = await container.get(DatabaseQueue)
        requeued = await store.retry_failed(job_id=job_id, queue=queue)
        print(f"Requeued {requeued} job(s).")


def forget_failed_job(*, job_id: UUID) -> None:
    """Delete one failed job permanently.

    Args:
        job_id: Identifier of the failed job.
    """
    asyncio.run(_forget_failed_job(job_id=job_id))


async def _forget_failed_job(*, job_id: UUID) -> None:
    """Delete the failed job and print whether it existed."""
    from ignite.app.queue.drivers import DatabaseQueue

    async with console_container() as container:
        store = await container.get(DatabaseQueue)
        if await store.forget_failed(job_id):
            print(f"Forgot failed job {job_id}.")
        else:
            print(f"No failed job {job_id}.")


def seed_load(
    *,
    users: int = 500,
    channels: int = 25,
    threads: int = 10_000,
    replies: int = 30_000,
    seed: int = 1234,
    purge: bool = False,
) -> None:
    """Seed or purge load-test data for local pagination checks.

    Args:
        users: Number of users to create.
        channels: Number of channels to create.
        threads: Number of threads to create.
        replies: Number of replies to create.
        seed: Random seed for reproducible data.
        purge: Whether to delete previously seeded data instead.
    """
    asyncio.run(
        _seed_load(
            users=users,
            channels=channels,
            threads=threads,
            replies=replies,
            seed=seed,
            purge=purge,
        ),
    )


async def _seed_load(
    *,
    users: int,
    channels: int,
    threads: int,
    replies: int,
    seed: int,
    purge: bool,
) -> None:
    """Run the load-test seeder or purge inside the container."""
    from sqlalchemy.ext.asyncio import AsyncEngine

    from ignite.database.seeders.load_test import (
        purge_load_test,
        seed_load_test,
    )

    async with console_container() as container:
        config = await container.get(Config)
        if config.get_str("app.env") != "local":
            message = "Refusing to seed load-test data unless APP_ENV=local."
            raise SystemExit(message)
        engine = await container.get(AsyncEngine)
        if purge:
            removed = await purge_load_test(engine)
            print(f"Removed {removed} load-test user(s) and their content.")
            return
        assigned = await seed_load_test(
            engine,
            users=users,
            channels=channels,
            threads=threads,
            replies=replies,
            seed=seed,
        )
        if assigned:
            print(
                f"Seeded {users} users, {channels} channels, "
                f"{threads} threads and {replies} replies. "
                "Sign in as any loadtest-*@example.com with password123.",
            )
        else:
            print("Note: no 'user' role found; run `make rbac-seed` first.")
