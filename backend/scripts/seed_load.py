"""Seed a large, realistic data set for local load and pagination testing.

Usage (from ``backend/``)::

    uv run python scripts/seed_load.py                 # 10,000 threads
    uv run python scripts/seed_load.py --threads 50000 --replies 200000
    uv run python scripts/seed_load.py --purge         # remove it again

Every seeded user has an email like ``loadtest-<n>@example.com`` and the
password ``password123``, so the data can be found and removed again. The
script refuses to run unless ``APP_ENV=local``.
"""

from __future__ import annotations

import argparse
import asyncio
import random
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from faker import Faker
from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncEngine

from ignite.app.models.channel import Channel
from ignite.app.models.reply import Reply
from ignite.app.models.role import Role, role_user
from ignite.app.models.thread import Thread
from ignite.app.models.user import User
from ignite.app.support.hashing import hash_password
from ignite.app.support.repository import Config
from ignite.bootstrap import create_container

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncConnection

EMAIL_PATTERN = "loadtest-%@example.com"
BATCH = 2000
HISTORY_DAYS = 90


def parse_args() -> argparse.Namespace:
    """Read the command line.

    Returns:
        The parsed arguments.
    """
    parser = argparse.ArgumentParser(
        description="Seed or purge load-test data."
    )
    parser.add_argument("--users", type=int, default=500)
    parser.add_argument("--channels", type=int, default=25)
    parser.add_argument("--threads", type=int, default=10_000)
    parser.add_argument("--replies", type=int, default=30_000)
    parser.add_argument("--seed", type=int, default=1234)
    parser.add_argument(
        "--purge",
        action="store_true",
        help="delete previously seeded load-test data and exit",
    )
    return parser.parse_args()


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


async def purge(engine: AsyncEngine) -> None:
    """Delete the seeded users; their channels, threads and replies cascade.

    Args:
        engine: Database engine.
    """
    async with engine.begin() as connection:
        result = await connection.execute(
            delete(User).where(User.email.like(EMAIL_PATTERN)),
        )
    print(f"Removed {result.rowcount} load-test user(s) and their content.")


async def seed(engine: AsyncEngine, args: argparse.Namespace) -> None:
    """Insert users, channels, threads and replies.

    Args:
        engine: Database engine.
        args: Parsed command line.
    """
    rng = random.Random(args.seed)  # noqa: S311
    faker = Faker()
    Faker.seed(args.seed)
    password = hash_password("password123")
    tag = f"{int(datetime.now(UTC).timestamp()):x}"

    async with engine.begin() as connection:
        existing = await connection.scalar(
            select(func.count())
            .select_from(User)
            .where(
                User.email.like(EMAIL_PATTERN),
            ),
        )
        offset = int(existing or 0)
        users = [
            {
                "name": faker.name(),
                "username": f"load-{tag}-{offset + n}",
                "email": f"loadtest-{tag}-{offset + n}@example.com",
                "password": password,
                "created_at": moment(rng),
                "updated_at": datetime.now(UTC),
            }
            for n in range(args.users)
        ]
        user_ids = await insert_ids(connection, User, users)

        role_id = await connection.scalar(
            select(Role.id).where(Role.slug == "user"),
        )
        if role_id is not None:
            await connection.execute(
                insert(role_user),
                [{"user_id": uid, "role_id": role_id} for uid in user_ids],
            )
        else:
            print("Note: no 'user' role found; run `make rbac-seed` first.")

        channel_ids = await insert_ids(
            connection,
            Channel,
            [
                {
                    "name": f"{faker.word().title()} {faker.word()} {n}",
                    "slug": f"load-{tag}-{n}",
                    "description": faker.sentence(),
                    "user_id": rng.choice(user_ids),
                    "created_at": (made := moment(rng)),
                    "updated_at": made,
                }
                for n in range(args.channels)
            ],
        )

        threads: list[dict[str, Any]] = []
        for n in range(args.threads):
            made = moment(rng)
            threads.append(
                {
                    "channel_id": rng.choice(channel_ids),
                    "user_id": rng.choice(user_ids),
                    "title": faker.sentence(nb_words=rng.randint(3, 9)),
                    "slug": f"load-{tag}-{n}",
                    "body": faker.paragraph(nb_sentences=rng.randint(2, 6)),
                    "created_at": made,
                    "updated_at": made,
                },
            )
        thread_ids = await insert_ids(connection, Thread, threads)
        created = {
            tid: t["created_at"]
            for tid, t in zip(thread_ids, threads, strict=True)
        }

        replies: list[dict[str, Any]] = []
        for _ in range(args.replies):
            thread_id = rng.choice(thread_ids)
            made = moment(rng, created[thread_id])
            replies.append(
                {
                    "thread_id": thread_id,
                    "user_id": rng.choice(user_ids),
                    "body": faker.paragraph(nb_sentences=rng.randint(1, 4)),
                    "created_at": made,
                    "updated_at": made,
                },
            )
        await insert_ids(connection, Reply, replies)

    print(
        f"Seeded {args.users} users, {args.channels} channels, "
        f"{args.threads} threads and {args.replies} replies. "
        "Sign in as any loadtest-*@example.com with password123.",
    )


async def main() -> None:
    """Run the script against the configured database."""
    args = parse_args()
    container = create_container()
    try:
        config = await container.get(Config)
        if config.get_str("app.env") != "local":
            message = "Refusing to seed load-test data unless APP_ENV=local."
            raise SystemExit(message)
        engine = await container.get(AsyncEngine)
        if args.purge:
            await purge(engine)
        else:
            await seed(engine, args)
    finally:
        await container.close()


if __name__ == "__main__":
    asyncio.run(main())
