"""SQLAlchemy rate limit repository.

This module implements the sQLAlchemy rate limit repository.
"""

import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import case, delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ignite.app.contracts.rate_limit import RateLimiter
from ignite.app.models.rate_limit import RateLimitRecord
from ignite.app.repositories.repository import Repository

PRUNE_ODDS = 100
MIN_RETENTION_SECONDS = 3600.0


class SqlRateLimitRepository(Repository[RateLimitRecord], RateLimiter):
    """Persist fixed-window request counters shared across workers.

    The fixed-window request counters shared across workers is persisted.
    """

    model = RateLimitRecord

    async def find_by_key(self, key: str) -> RateLimitRecord | None:
        """Return the counter for ``key`` or ``None``.

        Args:
            key: Lookup key.

        Returns:
            The counter for ``key`` or ``None``.
        """
        result = await self.session.scalars(
            select(RateLimitRecord).where(RateLimitRecord.key == key),
        )
        return result.first()

    async def hit(self, key: str, limit: int, window: float) -> bool:
        """Record a hit, returning whether it is within ``limit``.

        The counter is created or advanced by one atomic upsert, so
        concurrent requests for the same key are counted one by one and can
        never exceed ``limit`` together.

        Args:
            key: Lookup key.
            limit: Maximum number of records allowed.
            window: Window size in seconds.

        Returns:
            A hit, returning whether it is within ``limit``.
        """
        now = datetime.now(UTC)
        expired = RateLimitRecord.window_started_at <= now - timedelta(
            seconds=window,
        )
        statement = (
            insert(RateLimitRecord)
            .values(key=key, count=1, window_started_at=now)
            .on_conflict_do_update(
                index_elements=[RateLimitRecord.key],
                set_={
                    "count": case(
                        (expired, 1),
                        else_=RateLimitRecord.count + 1,
                    ),
                    "window_started_at": case(
                        (expired, now),
                        else_=RateLimitRecord.window_started_at,
                    ),
                },
            )
            .returning(RateLimitRecord.count)
        )
        count = (await self.session.execute(statement)).scalar_one()
        if secrets.randbelow(PRUNE_ODDS) == 0:
            await self.prune(window)
        return count <= limit

    async def clear(self, key: str) -> None:
        """Forget the counter for ``key``.

        Args:
            key: Lookup key.
        """
        await self.session.execute(
            delete(RateLimitRecord).where(RateLimitRecord.key == key),
        )

    async def prune(self, window: float) -> int:
        """Delete counters whose window ended long ago.

        Keys can come from clients, so counters that are never hit again
        would otherwise accumulate for ever.

        Args:
            window: Window size in seconds of the counters being kept.

        Returns:
            The number of counters removed.
        """
        retention = max(window * 2, MIN_RETENTION_SECONDS)
        cutoff = datetime.now(UTC) - timedelta(seconds=retention)
        result = await self.session.execute(
            delete(RateLimitRecord).where(
                RateLimitRecord.window_started_at <= cutoff,
            ),
        )
        return int(getattr(result, "rowcount", 0) or 0)


class SqlRateLimiter(RateLimiter):
    """Count hits in transactions of their own.

    A counter commits as soon as it is recorded, so it survives the request
    that recorded it failing and being rolled back. A failed login must still
    count against the limit.

    Attributes:
        sessions: Factory of short-lived sessions on the rate limit engine.
    """

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        """Store the session factory.

        Args:
            sessions: Factory of short-lived sessions on the rate limit engine.
        """
        self.sessions: async_sessionmaker[AsyncSession] = sessions

    async def hit(self, key: str, limit: int, window: float) -> bool:
        """Record a hit in its own transaction.

        Args:
            key: Lookup key.
            limit: Maximum number of records allowed.
            window: Window size in seconds.

        Returns:
            A hit, returning whether it is within ``limit``.
        """
        async with self.sessions() as session, session.begin():
            return await SqlRateLimitRepository(session).hit(
                key,
                limit,
                window,
            )

    async def clear(self, key: str) -> None:
        """Forget the counter for ``key`` in its own transaction.

        Args:
            key: Lookup key.
        """
        async with self.sessions() as session, session.begin():
            await SqlRateLimitRepository(session).clear(key)
