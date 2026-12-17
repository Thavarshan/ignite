"""Database-backed queue operations used by workers.

This module implements the database-backed queue operations used by workers.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from ignite.app.models.failed_job import FailedJobRecord
from ignite.app.models.job import JobRecord
from ignite.app.queue.job_snapshot import JobSnapshot

if TYPE_CHECKING:
    from collections.abc import Sequence
    from typing import Any
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncEngine


class DatabaseQueue:
    """Reserve, release, retry and remove persisted jobs.

    Attributes:
        _sessions: Session factory bound to the database engine.
        _retry_after: Seconds after which a reservation is considered stale.
    """

    def __init__(
        self,
        engine: AsyncEngine,
        *,
        retry_after: float = 90.0,
    ) -> None:
        """Create a queue bound to ``engine``.

        Args:
            engine: Async database engine.
            retry_after: Seconds after which a reservation is reclaimed.
        """
        self._sessions = async_sessionmaker(engine, expire_on_commit=False)
        self._retry_after = retry_after

    @property
    def retry_after(self) -> float:
        """Return the seconds after which a reserved job is reclaimed.

        Returns:
            The seconds after which a reserved job is reclaimed.
        """
        return self._retry_after

    async def reserve(
        self,
        *,
        queues: Sequence[str] | None = None,
        worker: str,
    ) -> JobSnapshot | None:
        """Reserve the next available job from ``queues`` for ``worker``.

        Args:
            queues: Queues to reserve from; every queue when omitted.
            worker: Identifier of the reserving worker.

        Returns:
            The reserved job, or ``None`` when no job is available.
        """
        now = datetime.now(UTC)
        stale = now - timedelta(seconds=self._retry_after)
        async with self._sessions() as session, session.begin():
            statement = select(JobRecord).where(
                JobRecord.available_at <= now,
                or_(
                    JobRecord.reserved_at.is_(None),
                    JobRecord.reserved_at <= stale,
                ),
            )
            if queues is not None:
                statement = statement.where(JobRecord.queue.in_(queues))
            statement = (
                statement.order_by(
                    JobRecord.available_at,
                    JobRecord.created_at,
                )
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            record = (await session.scalars(statement)).first()
            if record is None:
                return None
            record.reserved_at = now
            record.reserved_by = worker
            record.attempts += 1
            await session.flush()
            return self._snapshot(record)

    async def complete(self, job_id: UUID) -> None:
        """Remove a successfully processed job.

        Args:
            job_id: Identifier of the job.
        """
        await self._delete(job_id)

    async def fail(self, snapshot: JobSnapshot, error: Exception) -> None:
        """Record ``snapshot`` as failed, keeping what a retry needs.

        Args:
            snapshot: Job snapshot that exhausted its attempts.
            error: Exception that ended the last attempt.
        """
        async with self._sessions() as session, session.begin():
            session.add(
                FailedJobRecord(
                    id=snapshot.id,
                    queue=snapshot.queue,
                    name=snapshot.name,
                    payload=dict(snapshot.payload),
                    exception=type(error).__name__,
                    message=str(error),
                    attempts=snapshot.attempts,
                    max_attempts=snapshot.max_attempts,
                    timeout=snapshot.timeout,
                    backoff=list(snapshot.backoff),
                ),
            )
            await session.execute(
                delete(JobRecord).where(JobRecord.id == snapshot.id),
            )

    async def failed_size(self, queue: str | None = None) -> int:
        """Return the number of failed jobs in ``queue``.

        Args:
            queue: Name of the queue.

        Returns:
            The number of failed jobs in ``queue``.
        """
        return await self._count(FailedJobRecord, queue)

    async def retry_failed(
        self,
        *,
        job_id: UUID | None = None,
        queue: str | None = None,
    ) -> int:
        """Move failed jobs back to the queue as fresh jobs.

        Each job keeps its identifier, payload and retry settings, and starts
        again with no attempts.

        Args:
            job_id: Identifier of one failed job; every failed job when omitted.
            queue: Name of the queue; every queue when omitted.

        Returns:
            The number of jobs moved back to the queue.
        """
        async with self._sessions() as session, session.begin():
            statement = select(FailedJobRecord)
            if job_id is not None:
                statement = statement.where(FailedJobRecord.id == job_id)
            if queue is not None:
                statement = statement.where(FailedJobRecord.queue == queue)
            failed = (await session.scalars(statement)).all()
            now = datetime.now(UTC)
            for record in failed:
                session.add(
                    JobRecord(
                        id=record.id,
                        queue=record.queue,
                        name=record.name,
                        payload=record.payload,
                        attempts=0,
                        max_attempts=record.max_attempts,
                        timeout=record.timeout,
                        backoff=record.backoff,
                        available_at=now,
                    ),
                )
                await session.delete(record)
            return len(failed)

    async def forget_failed(self, job_id: UUID) -> bool:
        """Delete one failed job permanently.

        Args:
            job_id: Identifier of the failed job.

        Returns:
            Whether a failed job with ``job_id`` existed.
        """
        async with self._sessions() as session, session.begin():
            deleted = await session.scalars(
                delete(FailedJobRecord)
                .where(FailedJobRecord.id == job_id)
                .returning(FailedJobRecord.id),
            )
            return deleted.first() is not None

    async def release(self, job_id: UUID, *, delay: float) -> None:
        """Return a failed job to the queue after ``delay`` seconds.

        Args:
            job_id: Identifier of the job.
            delay: Delay in seconds before the next attempt.
        """
        async with self._sessions() as session, session.begin():
            record = await session.get(JobRecord, job_id)
            if record is None:
                return
            record.reserved_at = None
            record.reserved_by = None
            record.available_at = datetime.now(UTC) + timedelta(
                seconds=delay,
            )

    async def size(self, queue: str | None = None) -> int:
        """Return the number of jobs in ``queue``.

        Args:
            queue: Name of the queue.

        Returns:
            The number of jobs in ``queue``.
        """
        return await self._count(JobRecord, queue)

    async def clear(self, queue: str | None = None) -> int:
        """Delete every job in ``queue`` and return the count.

        Args:
            queue: Name of the queue.

        Returns:
            The number of jobs removed.
        """
        removed = await self._count(JobRecord, queue)
        async with self._sessions() as session, session.begin():
            statement = delete(JobRecord)
            if queue is not None:
                statement = statement.where(JobRecord.queue == queue)
            await session.execute(statement)
        return removed

    async def _count(self, model: Any, queue: str | None) -> int:
        """Return the number of ``model`` rows in ``queue``."""
        async with self._sessions() as session:
            statement = select(func.count()).select_from(model)
            if queue is not None:
                statement = statement.where(model.queue == queue)
            return int(await session.scalar(statement) or 0)

    async def _delete(self, job_id: UUID) -> None:
        """Delete one job by identifier."""
        async with self._sessions() as session, session.begin():
            await session.execute(
                delete(JobRecord).where(JobRecord.id == job_id),
            )

    @staticmethod
    def _snapshot(record: JobRecord) -> JobSnapshot:
        """Build an immutable snapshot from ``record``."""
        return JobSnapshot(
            id=record.id,
            queue=record.queue,
            name=record.name,
            payload=dict(record.payload),
            attempts=record.attempts,
            max_attempts=record.max_attempts,
            timeout=record.timeout,
            backoff=tuple(record.backoff),
        )
