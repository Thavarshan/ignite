"""Seed a large, realistic data set for local load and pagination testing.

Every seeded user has an email like ``loadtest-<n>@example.com`` and the
password ``password123``, so the data can be found and removed again.
"""

from __future__ import annotations

import random
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from faker import Faker
from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncSession

from ignite.app.models.channel import Channel
from ignite.app.models.reply import Reply
from ignite.app.models.role import Role, role_user
from ignite.app.models.thread import Thread
from ignite.app.models.user import User
from ignite.app.support.hashing import hash_password
from ignite.app.support.repository import Config  # noqa: TC001 — Dishka resolves it.
from ignite.database.seeders.seeder import Seeder

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Iterable

EMAIL_PATTERN = "loadtest-%@example.com"
BATCH = 2000
HISTORY_DAYS = 90
DEFAULT_LOAD_USERS = 1_000_000
DEFAULT_LOAD_CHANNELS = 25
DEFAULT_LOAD_THREADS = 1_000_000
DEFAULT_LOAD_REPLIES = 30_000
DEFAULT_LOAD_TAG = "default"


@dataclass
class _SeedState:
    """Shared state for the load-test seeding helpers.

    Attributes:
        connection: Open connection inside the seeding transaction.
        rng: Random generator controlling reproducible fixtures.
        faker: Faker instance generating names and prose.
        tag: Unique prefix isolating this seeded data set.
    """

    connection: AsyncConnection
    rng: random.Random
    faker: Faker
    tag: str
    user_ids: list[int] = field(default_factory=list[int])
    channel_ids: list[int] = field(default_factory=list[int])
    thread_ids: list[int] = field(default_factory=list[int])
    thread_created: list[datetime] = field(default_factory=list[datetime])


@dataclass(frozen=True)
class _LoadSeedOptions:
    """Requested totals and generation settings for one load-test dataset.

    The options decide whether a dataset is appended or ensured idempotently.
    """

    users: int
    channels: int
    threads: int
    replies: int
    seed: int
    tag: str
    ensure: bool


class LoadTestSeeder(Seeder):
    """Ensure the configured full-size load-test dataset exists locally.

    The default seeder is guarded so it cannot run outside local development.
    """

    def __init__(self, config: Config, session: AsyncSession) -> None:
        """Store the environment configuration and database session.

        Args:
            config: Application environment settings.
            session: Request-scoped database session.
        """
        self.config = config
        self.session = session

    async def run(self) -> None:
        """Ensure the default load-test dataset exists in local development.

        The inserted users, channels, threads, and replies are batched.
        """
        if self.config.require_str("app.env") != "local":
            message = "Load-test seeding is available only with APP_ENV=local."
            raise RuntimeError(message)
        print(
            "Ensuring load-test data: "
            f"{DEFAULT_LOAD_USERS:,} users, "
            f"{DEFAULT_LOAD_CHANNELS:,} channels, "
            f"{DEFAULT_LOAD_THREADS:,} threads and "
            f"{DEFAULT_LOAD_REPLIES:,} replies.",
        )
        connection = await self.session.connection()
        await seed_default_load_test(connection)


def batches(
    rows: Iterable[dict[str, Any]],
) -> Iterable[list[dict[str, Any]]]:
    """Yield bounded batches so large seed runs do not retain every row.

    The final batch may contain fewer than ``BATCH`` rows.
    """
    batch: list[dict[str, Any]] = []
    for row in rows:
        batch.append(row)
        if len(batch) == BATCH:
            yield batch
            batch = []
    if batch:
        yield batch


@asynccontextmanager
async def _connection_context(
    source: AsyncEngine | AsyncConnection,
) -> AsyncGenerator[AsyncConnection, None]:
    """Use an existing transaction or open one for an engine."""
    if isinstance(source, AsyncConnection):
        yield source
        return
    async with source.begin() as connection:
        yield connection


async def insert_ids(
    connection: AsyncConnection,
    model: Any,
    rows: Iterable[dict[str, Any]],
) -> list[int]:
    """Insert ``rows`` in batches and return their new identifiers in order.

    Args:
        connection: Open connection inside a transaction.
        model: Model whose table receives the rows.
        rows: Column values for each row.

    Returns:
        The identifier of every inserted row, in the order given.
    """
    ids: list[int] = []
    for batch in batches(rows):
        result = await connection.execute(
            insert(model).returning(
                model.id,
                sort_by_parameter_order=True,
            ),
            batch,
        )
        ids.extend(result.scalars().all())
    return ids


async def insert_rows(
    connection: AsyncConnection,
    statement: Any,
    rows: Iterable[dict[str, Any]],
) -> None:
    """Insert arbitrary row mappings in bounded batches.

    Args:
        connection: Open connection inside a transaction.
        statement: Insert statement to execute for each batch.
        rows: Row mappings to insert.
    """
    for batch in batches(rows):
        await connection.execute(statement, batch)


def moment(rng: random.Random, after: datetime | None = None) -> datetime:
    """Pick a random time in the last ``HISTORY_DAYS`` days.

    Args:
        rng: Random generator.
        after: Earliest allowed time; defaults to the start of the history.

    Returns:
        A time no earlier than ``after`` and no later than now.
    """
    now = datetime.now(UTC)
    start = after or now - timedelta(days=HISTORY_DAYS)
    span = max((now - start).total_seconds(), 1.0)
    return start + timedelta(seconds=rng.random() * span)


async def purge_load_test(engine: AsyncEngine) -> int:
    """Delete the seeded users; their channels, threads and replies cascade.

    Args:
        engine: Database engine.

    Returns:
        The number of removed load-test users.
    """
    async with engine.begin() as connection:
        result = await connection.execute(
            delete(User).where(User.email.like(EMAIL_PATTERN)),
        )
    return int(result.rowcount or 0)


async def seed_load_test(
    engine: AsyncEngine,
    *,
    users: int = 500,
    channels: int = 25,
    threads: int = 10_000,
    replies: int = 30_000,
    seed: int = 1234,
) -> bool:
    """Add a load-test dataset for the requested record counts.

    Args:
        engine: Database engine.
        users: Number of users to create.
        channels: Number of channels to create.
        threads: Number of threads to create.
        replies: Number of replies to create.
        seed: Random seed for reproducible data.

    Returns:
        True when the default ``user`` role exists and was assigned.
    """
    options = _LoadSeedOptions(
        users=users,
        channels=channels,
        threads=threads,
        replies=replies,
        seed=seed,
        tag=f"{int(datetime.now(UTC).timestamp()):x}",
        ensure=False,
    )
    async with _connection_context(engine) as connection:
        return await _seed_dataset(connection, options)


async def seed_default_load_test(connection: AsyncConnection) -> bool:
    """Ensure the stable default local load-test dataset exists.

    Args:
        connection: Open connection inside the caller's transaction.

    Returns:
        True when the default ``user`` role exists and was assigned.
    """
    options = _LoadSeedOptions(
        users=DEFAULT_LOAD_USERS,
        channels=DEFAULT_LOAD_CHANNELS,
        threads=DEFAULT_LOAD_THREADS,
        replies=DEFAULT_LOAD_REPLIES,
        seed=1234,
        tag=DEFAULT_LOAD_TAG,
        ensure=True,
    )
    return await _seed_dataset(connection, options)


async def _seed_dataset(
    connection: AsyncConnection,
    options: _LoadSeedOptions,
) -> bool:
    """Create or extend one tagged dataset in the caller's transaction."""
    if (
        min(options.users, options.channels, options.threads, options.replies)
        < 0
    ):
        message = "Load-test record counts cannot be negative."
        raise ValueError(message)
    rng = random.Random(options.seed)  # noqa: S311  # nosec B311
    faker = Faker()
    faker.seed_instance(options.seed)
    state = _SeedState(
        connection=connection,
        rng=rng,
        faker=faker,
        tag=options.tag,
    )
    role_id = await connection.scalar(
        select(Role.id).where(Role.slug == "user"),
    )
    user_pattern = f"loadtest-{options.tag}-%@example.com"
    entity_pattern = f"load-{options.tag}-%"
    existing_users = await _count_matches(
        connection,
        User,
        User.email,
        user_pattern if options.ensure else EMAIL_PATTERN,
    )
    existing_channels = await _count_matches(
        connection,
        Channel,
        Channel.slug,
        entity_pattern,
    )
    existing_threads = await _count_matches(
        connection,
        Thread,
        Thread.slug,
        entity_pattern,
    )
    existing_replies = (
        await _count_replies(connection, entity_pattern)
        if options.ensure
        else 0
    )
    if _dataset_is_complete(
        options,
        existing_users,
        existing_channels,
        existing_threads,
        existing_replies,
    ):
        return role_id is not None

    await _seed_dataset_users(
        state,
        options,
        hash_password("password123"),
        existing_users,
        role_id,
        user_pattern,
    )
    await _seed_dataset_channels(
        state,
        options,
        existing_channels,
        entity_pattern,
    )
    await _seed_dataset_threads(
        state,
        options,
        existing_threads,
    )
    await _seed_dataset_replies(
        state,
        options,
        existing_threads,
        existing_replies,
        entity_pattern,
    )
    return role_id is not None


async def _count_matches(
    connection: AsyncConnection,
    model: Any,
    column: Any,
    pattern: str,
) -> int:
    """Count records for a model whose selected column matches a pattern."""
    result = await connection.scalar(
        select(func.count()).select_from(model).where(column.like(pattern)),
    )
    return int(result or 0)


async def _count_replies(
    connection: AsyncConnection,
    thread_pattern: str,
) -> int:
    """Count replies under threads belonging to one dataset."""
    result = await connection.scalar(
        select(func.count())
        .select_from(Reply)
        .join(Thread, Reply.thread_id == Thread.id)
        .where(Thread.slug.like(thread_pattern)),
    )
    return int(result or 0)


def _dataset_is_complete(
    options: _LoadSeedOptions,
    users: int,
    channels: int,
    threads: int,
    replies: int,
) -> bool:
    """Return whether all requested minimum totals have been met."""
    return options.ensure and (
        users >= options.users
        and channels >= options.channels
        and threads >= options.threads
        and replies >= options.replies
    )


async def _seed_dataset_users(
    state: _SeedState,
    options: _LoadSeedOptions,
    password: str,
    existing: int,
    role_id: int | None,
    user_pattern: str,
) -> None:
    """Create missing dataset users and retain their identifiers."""
    count = (
        max(options.users - existing, 0) if options.ensure else options.users
    )
    new_ids = await _seed_users(state, password, existing, count)
    if role_id is not None:
        await insert_rows(
            state.connection,
            insert(role_user),
            ({"user_id": uid, "role_id": role_id} for uid in new_ids),
        )
    state.user_ids = new_ids
    if options.ensure and existing > 0:
        state.user_ids = list(
            (
                await state.connection.scalars(
                    select(User.id)
                    .where(User.email.like(user_pattern))
                    .order_by(User.id),
                )
            ).all(),
        )


async def _seed_dataset_channels(
    state: _SeedState,
    options: _LoadSeedOptions,
    existing: int,
    entity_pattern: str,
) -> None:
    """Create missing channels and retain their identifiers."""
    if (options.channels or options.threads or options.replies) and not (
        state.user_ids
    ):
        message = "At least one load-test user is required for content."
        raise ValueError(message)
    count = (
        max(options.channels - existing, 0)
        if options.ensure
        else options.channels
    )
    state.channel_ids = await _seed_channels(
        state,
        state.user_ids,
        existing if options.ensure else 0,
        count,
    )
    if options.ensure and existing > 0:
        state.channel_ids = list(
            (
                await state.connection.scalars(
                    select(Channel.id)
                    .where(Channel.slug.like(entity_pattern))
                    .order_by(Channel.id),
                )
            ).all(),
        )


async def _seed_dataset_threads(
    state: _SeedState,
    options: _LoadSeedOptions,
    existing: int,
) -> None:
    """Create missing threads and retain their creation timestamps."""
    if options.threads and not state.channel_ids:
        message = "At least one load-test channel is required for threads."
        raise ValueError(message)
    count = (
        max(options.threads - existing, 0)
        if options.ensure
        else options.threads
    )
    state.thread_ids, state.thread_created = await _seed_threads(
        state,
        state.user_ids,
        state.channel_ids,
        existing if options.ensure else 0,
        count,
    )


async def _seed_dataset_replies(
    state: _SeedState,
    options: _LoadSeedOptions,
    existing_threads: int,
    existing_replies: int,
    entity_pattern: str,
) -> None:
    """Add the missing number of replies to the selected dataset."""
    count = (
        max(options.replies - existing_replies, 0)
        if options.ensure
        else options.replies
    )
    if options.ensure and count and existing_threads > 0:
        rows = (
            await state.connection.execute(
                select(Thread.id, Thread.created_at)
                .where(Thread.slug.like(entity_pattern))
                .order_by(Thread.id),
            )
        ).all()
        state.thread_ids = [row.id for row in rows]
        state.thread_created = [row.created_at for row in rows]
    await _seed_replies(
        state,
        state.user_ids,
        state.thread_ids,
        state.thread_created,
        count,
    )


async def _seed_users(
    state: _SeedState,
    password: str,
    offset: int,
    count: int,
) -> list[int]:
    """Insert load-test users and return their identifiers.

    Args:
        state: Shared seeding state.
        password: Already-hashed password for every seeded user.
        offset: Existing load-test user count used for unique numbering.
        count: Number of users to create.

    Returns:
        Identifiers of the inserted users.
    """
    now = datetime.now(UTC)
    users = (
        {
            "name": state.faker.name(),
            "username": f"load-{state.tag}-{offset + number}",
            "email": f"loadtest-{state.tag}-{offset + number}@example.com",
            "password": password,
            "created_at": moment(state.rng),
            "updated_at": now,
        }
        for number in range(count)
    )
    return await insert_ids(state.connection, User, users)


async def _seed_channels(
    state: _SeedState,
    user_ids: list[int],
    offset: int,
    count: int,
) -> list[int]:
    """Insert load-test channels and return their identifiers.

    Args:
        state: Shared seeding state.
        user_ids: Users available as channel owners.
        offset: Existing channel count used for unique slugs.
        count: Number of channels to create.

    Returns:
        Identifiers of the inserted channels.
    """
    rows = (
        {
            "name": (
                f"{state.faker.word().title()} "
                f"{state.faker.word()} {offset + number}"
            ),
            "slug": f"load-{state.tag}-{offset + number}",
            "description": state.faker.sentence(),
            "user_id": state.rng.choice(user_ids),
            "created_at": made,
            "updated_at": made,
        }
        for number in range(count)
        for made in [moment(state.rng)]
    )
    return await insert_ids(state.connection, Channel, rows)


async def _seed_threads(
    state: _SeedState,
    user_ids: list[int],
    channel_ids: list[int],
    offset: int,
    count: int,
) -> tuple[list[int], list[datetime]]:
    """Insert load-test threads and return them with creation times.

    Args:
        state: Shared seeding state.
        user_ids: Users available as thread authors.
        channel_ids: Channels receiving the threads.
        offset: Existing thread count used for unique slugs.
        count: Number of threads to create.

    Returns:
        Inserted thread identifiers and their creation timestamps.
    """
    rows = (
        {
            "channel_id": state.rng.choice(channel_ids),
            "user_id": state.rng.choice(user_ids),
            "title": state.faker.sentence(
                nb_words=state.rng.randint(3, 9),
            ),
            "slug": f"load-{state.tag}-{offset + number}",
            "body": state.faker.paragraph(nb_sentences=2),
            "created_at": made,
            "updated_at": made,
        }
        for number in range(count)
        for made in [moment(state.rng)]
    )
    thread_ids: list[int] = []
    created: list[datetime] = []
    for batch in batches(rows):
        result = await state.connection.execute(
            insert(Thread).returning(
                Thread.id,
                sort_by_parameter_order=True,
            ),
            batch,
        )
        thread_ids.extend(result.scalars().all())
        created.extend(row["created_at"] for row in batch)
    return thread_ids, created


async def _seed_replies(
    state: _SeedState,
    user_ids: list[int],
    thread_ids: list[int],
    created: list[datetime],
    count: int,
) -> None:
    """Insert load-test replies under seeded threads.

    Args:
        state: Shared seeding state.
        user_ids: Users available as reply authors.
        thread_ids: Threads receiving the replies.
        created: Creation times aligned with ``thread_ids``.
        count: Number of replies to create.
    """
    if count and not thread_ids:
        message = "At least one load-test thread is required for replies."
        raise ValueError(message)
    rows = (
        {
            "thread_id": thread_ids[index],
            "user_id": state.rng.choice(user_ids),
            "body": state.faker.paragraph(nb_sentences=2),
            "created_at": made,
            "updated_at": made,
        }
        for _ in range(count)
        for index in [state.rng.randrange(len(thread_ids))]
        for made in [moment(state.rng, created[index])]
    )
    await insert_rows(state.connection, insert(Reply), rows)
