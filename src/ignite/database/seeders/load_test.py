"""Seed a large, realistic data set for local load and pagination testing.

Every seeded user has an email like ``loadtest-<n>@example.com`` and the
password ``password123``, so the data can be found and removed again.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from faker import Faker
from sqlalchemy import delete, func, insert, select

from ignite.app.models.channel import Channel
from ignite.app.models.reply import Reply
from ignite.app.models.role import Role, role_user
from ignite.app.models.thread import Thread
from ignite.app.models.user import User
from ignite.app.support.hashing import hash_password

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

EMAIL_PATTERN = "loadtest-%@example.com"
BATCH = 2000
HISTORY_DAYS = 90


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


async def insert_ids(
    connection: AsyncConnection,
    model: Any,
    rows: list[dict[str, Any]],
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
    for start in range(0, len(rows), BATCH):
        result = await connection.execute(
            insert(model).returning(
                model.id,
                sort_by_parameter_order=True,
            ),
            rows[start : start + BATCH],
        )
        ids.extend(result.scalars().all())
    return ids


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
    """Insert users, channels, threads and replies.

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
    rng = random.Random(seed)  # noqa: S311  # nosec B311
    faker = Faker()
    Faker.seed(seed)
    password = hash_password("password123")
    tag = f"{int(datetime.now(UTC).timestamp()):x}"
    async with engine.begin() as connection:
        role_id = await connection.scalar(
            select(Role.id).where(Role.slug == "user"),
        )
        existing = await connection.scalar(
            select(func.count())
            .select_from(User)
            .where(User.email.like(EMAIL_PATTERN)),
        )
        offset = int(existing or 0)
        state = _SeedState(
            connection=connection,
            rng=rng,
            faker=faker,
            tag=tag,
        )
        user_ids = await _seed_users(state, password, offset, users)
        if role_id is not None:
            await connection.execute(
                insert(role_user),
                [{"user_id": uid, "role_id": role_id} for uid in user_ids],
            )
        channel_ids = await _seed_channels(state, user_ids, channels)
        thread_ids, created = await _seed_threads(
            state,
            user_ids,
            channel_ids,
            threads,
        )
        await _seed_replies(
            state,
            user_ids,
            thread_ids,
            created,
            replies,
        )
    return role_id is not None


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
    users = [
        {
            "name": state.faker.name(),
            "username": f"load-{state.tag}-{offset + number}",
            "email": f"loadtest-{state.tag}-{offset + number}@example.com",
            "password": password,
            "created_at": moment(state.rng),
            "updated_at": now,
        }
        for number in range(count)
    ]
    return await insert_ids(state.connection, User, users)


async def _seed_channels(
    state: _SeedState,
    user_ids: list[int],
    count: int,
) -> list[int]:
    """Insert load-test channels and return their identifiers.

    Args:
        state: Shared seeding state.
        user_ids: Users available as channel owners.
        count: Number of channels to create.

    Returns:
        Identifiers of the inserted channels.
    """
    rows: list[dict[str, Any]] = []
    for number in range(count):
        made = moment(state.rng)
        rows.append(
            {
                "name": (
                    f"{state.faker.word().title()} "
                    f"{state.faker.word()} {number}"
                ),
                "slug": f"load-{state.tag}-{number}",
                "description": state.faker.sentence(),
                "user_id": state.rng.choice(user_ids),
                "created_at": made,
                "updated_at": made,
            },
        )
    return await insert_ids(state.connection, Channel, rows)


async def _seed_threads(
    state: _SeedState,
    user_ids: list[int],
    channel_ids: list[int],
    count: int,
) -> tuple[list[int], dict[int, datetime]]:
    """Insert load-test threads and return them with creation times.

    Args:
        state: Shared seeding state.
        user_ids: Users available as thread authors.
        channel_ids: Channels receiving the threads.
        count: Number of threads to create.

    Returns:
        Inserted thread identifiers and their creation timestamps.
    """
    rows: list[dict[str, Any]] = []
    for number in range(count):
        made = moment(state.rng)
        rows.append(
            {
                "channel_id": state.rng.choice(channel_ids),
                "user_id": state.rng.choice(user_ids),
                "title": state.faker.sentence(
                    nb_words=state.rng.randint(3, 9),
                ),
                "slug": f"load-{state.tag}-{number}",
                "body": state.faker.paragraph(
                    nb_sentences=state.rng.randint(2, 6),
                ),
                "created_at": made,
                "updated_at": made,
            },
        )
    thread_ids = await insert_ids(state.connection, Thread, rows)
    created = {
        thread_id: row["created_at"]
        for thread_id, row in zip(thread_ids, rows, strict=True)
    }
    return thread_ids, created


async def _seed_replies(
    state: _SeedState,
    user_ids: list[int],
    thread_ids: list[int],
    created: dict[int, datetime],
    count: int,
) -> None:
    """Insert load-test replies under seeded threads.

    Args:
        state: Shared seeding state.
        user_ids: Users available as reply authors.
        thread_ids: Threads receiving the replies.
        created: Creation time of each thread used to order replies.
        count: Number of replies to create.
    """
    rows: list[dict[str, Any]] = []
    for _ in range(count):
        thread_id = state.rng.choice(thread_ids)
        made = moment(state.rng, created[thread_id])
        rows.append(
            {
                "thread_id": thread_id,
                "user_id": state.rng.choice(user_ids),
                "body": state.faker.paragraph(
                    nb_sentences=state.rng.randint(1, 4),
                ),
                "created_at": made,
                "updated_at": made,
            },
        )
    await insert_ids(state.connection, Reply, rows)
