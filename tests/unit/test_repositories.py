"""Tests for the repository layer."""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from ignite.app.models.rate_limit import RateLimitRecord
from ignite.app.models.user import User
from ignite.app.repositories.rate_limit import (
    SqlRateLimiter,
    SqlRateLimitRepository,
)
from ignite.app.repositories.user import SqlUserRepository
from ignite.app.repositories.user_activity import SqlUserActivityRepository


async def test_add_flushes_generated_values(session: AsyncSession) -> None:
    """Flush a new record so generated columns are populated."""
    repository = SqlUserRepository(session)

    user = await repository.add(
        User(
            name="Ada", username="ada", email="ada@example.com", password="hash"
        ),
    )

    assert user.id is not None
    assert await repository.find(user.id) is user


async def test_all(session: AsyncSession) -> None:
    """Read every record."""
    repository = SqlUserRepository(session)

    first = await repository.add(
        User(
            name="Ada", username="ada", email="ada@example.com", password="hash"
        ),
    )
    second = await repository.add(
        User(
            name="Grace",
            username="grace",
            email="grace@example.com",
            password="hash",
        ),
    )

    records = await repository.all()

    assert {record.email for record in records} == {
        "ada@example.com",
        "grace@example.com",
    }
    assert {first.id, second.id} == {record.id for record in records}


async def test_find_by_email_and_exists(session: AsyncSession) -> None:
    """Look users up by their email address."""
    repository = SqlUserRepository(session)
    user = await repository.add(
        User(
            name="Ada", username="ada", email="ada@example.com", password="hash"
        ),
    )

    assert await repository.find_by_email("ada@example.com") is user
    assert await repository.email_exists("ada@example.com")
    assert await repository.find_by_email("missing@example.com") is None
    assert not await repository.email_exists("missing@example.com")


async def test_user_activity_record_is_idempotent(
    session: AsyncSession,
) -> None:
    """Ignore a redelivered event without duplicating its activity row."""
    user = await SqlUserRepository(session).add(
        User(
            name="Ada",
            username="ada",
            email="ada@example.com",
            password="hash",
        ),
    )
    repository = SqlUserActivityRepository(session)
    event_id = uuid4()
    occurred_at = datetime.now(UTC)
    await repository.record(
        event_id=event_id,
        user_id=user.id,
        actor_user_id=user.id,
        action="auth.login",
        details=None,
        occurred_at=occurred_at,
    )
    await repository.record(
        event_id=event_id,
        user_id=user.id,
        actor_user_id=user.id,
        action="auth.logout",
        details=None,
        occurred_at=occurred_at,
    )

    entries = await repository.list_for_user(user.id)
    assert len(entries) == 1
    assert entries[0].action == "auth.login"
    assert await repository.count_for_user(user.id) == 1


async def test_delete_removes_record(session: AsyncSession) -> None:
    """Delete a record from the database."""
    repository = SqlUserRepository(session)
    user = await repository.add(
        User(
            name="Ada", username="ada", email="ada@example.com", password="hash"
        ),
    )

    await repository.delete(user)
    await session.flush()

    assert await repository.find(user.id) is None


async def test_rate_limit_hit_blocks_after_the_limit(
    session: AsyncSession,
) -> None:
    """Allow hits up to the limit and reject the next one."""
    repository = SqlRateLimitRepository(session)

    assert await repository.hit("key", 2, 60.0)
    assert await repository.hit("key", 2, 60.0)
    assert not await repository.hit("key", 2, 60.0)


async def test_rate_limit_hit_resets_expired_windows(
    session: AsyncSession,
) -> None:
    """Start a fresh window once the previous one has expired."""
    repository = SqlRateLimitRepository(session)
    assert await repository.hit("key", 1, 60.0)

    record = await repository.find_by_key("key")
    assert record is not None
    record.window_started_at = datetime.now(UTC) - timedelta(seconds=120)
    await session.flush()

    assert await repository.hit("key", 1, 60.0)


async def test_rate_limit_hit_advances_an_existing_counter(
    session: AsyncSession,
) -> None:
    """Add to a counter that already exists instead of replacing it."""
    repository = SqlRateLimitRepository(session)
    await repository.save(
        RateLimitRecord(
            key="existing",
            count=1,
            window_started_at=datetime.now(UTC),
        ),
    )

    assert await repository.hit("existing", 5, 60.0)

    record = await repository.find_by_key("existing")
    assert record is not None
    await session.refresh(record)
    assert record.count == 2


async def test_rate_limit_prune_removes_only_stale_counters(
    session: AsyncSession,
) -> None:
    """Drop counters from long-finished windows and keep recent ones."""
    repository = SqlRateLimitRepository(session)
    now = datetime.now(UTC)
    for key, age in (("stale", timedelta(hours=3)), ("fresh", timedelta(0))):
        await repository.save(
            RateLimitRecord(key=key, count=1, window_started_at=now - age),
        )

    removed = await repository.prune(60.0)

    assert removed == 1
    assert await repository.find_by_key("stale") is None
    assert await repository.find_by_key("fresh") is not None


async def test_rate_limit_hit_prunes_stale_counters_occasionally(
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Clean up old counters as a side effect of recording hits."""
    repository = SqlRateLimitRepository(session)
    await repository.save(
        RateLimitRecord(
            key="stale",
            count=1,
            window_started_at=datetime.now(UTC) - timedelta(hours=3),
        ),
    )

    def always_prune(_: int) -> int:
        return 0

    monkeypatch.setattr(
        "ignite.app.repositories.rate_limit.secrets.randbelow",
        always_prune,
    )

    assert await repository.hit("current", 5, 60.0)

    assert await repository.find_by_key("stale") is None


async def test_rate_limit_hit_never_exceeds_the_limit_concurrently(
    engine: AsyncEngine,
) -> None:
    """Allow exactly the limit when many requests hit at the same moment."""
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def attempt() -> bool:
        async with sessions() as concurrent:
            allowed = await SqlRateLimitRepository(concurrent).hit(
                "burst",
                5,
                60.0,
            )
            await concurrent.commit()
            return allowed

    results = await asyncio.gather(*(attempt() for _ in range(40)))

    assert sum(results) == 5


async def test_autonomous_rate_limiter_counts_survive_a_rollback(
    engine: AsyncEngine,
) -> None:
    """Keep a counter even when the request that recorded it is rolled back."""
    limiter = SqlRateLimiter(async_sessionmaker(engine))

    async with AsyncSession(engine) as request:
        assert await limiter.hit("login", 1, 60.0)
        await request.rollback()

    assert not await limiter.hit("login", 1, 60.0)


async def test_autonomous_rate_limiter_clear_forgets_the_counter(
    engine: AsyncEngine,
) -> None:
    """Start counting again once a counter has been cleared."""
    limiter = SqlRateLimiter(async_sessionmaker(engine))
    assert await limiter.hit("login", 1, 60.0)
    assert not await limiter.hit("login", 1, 60.0)

    await limiter.clear("login")

    assert await limiter.hit("login", 1, 60.0)
