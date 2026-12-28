"""Asynchronous queue worker.

This module implements the asynchronous queue worker.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING
from uuid import uuid4

import structlog
from dishka.exceptions import (
    GraphMissingFactoryError,
    NoActiveFactoryError,
    NoContextValueError,
    NoFactoryError,
)
from pydantic import ValidationError

from ignite.app.contracts.workflow_manager import WorkflowManager
from ignite.app.events import OutboxRelay
from ignite.app.exceptions import InvalidJobError, InvalidModelError
from ignite.app.jobs.registry import resolve_job
from ignite.app.observability.error_reporting import report_error
from ignite.app.observability.metrics import JOBS
from ignite.app.queue.job_resolver import JobResolver
from ignite.app.support.garbage import collect_garbage_async
from ignite.app.support.repository import Config

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dishka import AsyncContainer

    from ignite.app.queue.drivers import DatabaseQueue
    from ignite.app.queue.job_snapshot import JobSnapshot

logger = structlog.get_logger(__name__)

PERMANENT_ERRORS = (
    InvalidJobError,
    InvalidModelError,
    ValidationError,
    GraphMissingFactoryError,
    NoActiveFactoryError,
    NoContextValueError,
    NoFactoryError,
)


class QueueWorker:
    """Consume queued jobs with a configurable concurrency.

    Attributes:
        _queue: Name of the queue.
        _container: Dishka container.
        concurrency: Maximum number of concurrent executions.
        _poll_interval: Poll interval.
        gc_every_jobs: Gc every jobs.
    """

    def __init__(
        self,
        queue: DatabaseQueue,
        container: AsyncContainer,
        *,
        concurrency: int = 4,
        poll_interval: float = 0.5,
        gc_every_jobs: int = 100,
    ) -> None:
        """Store the queue, container and worker settings.

        Args:
            queue: Name of the queue.
            container: Dishka container.
            concurrency: Maximum number of concurrent executions.
            poll_interval: Poll interval.
            gc_every_jobs: Gc every jobs.
        """
        self._queue = queue
        self._container = container
        self._concurrency = max(concurrency, 1)
        self._poll_interval = poll_interval
        self._gc_every_jobs = max(gc_every_jobs, 1)
        self._jobs_processed = 0
        self._worker_id = uuid4().hex

    async def work(
        self,
        *,
        queues: Sequence[str] | None = None,
        concurrency: int | None = None,
        once: bool = False,
    ) -> None:
        """Process jobs until cancelled, or once when ``once`` is true.

        Args:
            queues: Queues to process; every queue when omitted.
            concurrency: Maximum number of concurrent executions.
            once: Whether to process a single item before returning.
        """
        workers = max(concurrency or self._concurrency, 1)
        tasks = [
            asyncio.create_task(self._consume(queues, once))
            for _ in range(workers)
        ]
        if not once:
            tasks.append(asyncio.create_task(self._relay_outbox()))
        try:
            await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _relay_outbox(self) -> None:
        """Deliver stored events that no request delivered, on an interval.

        A failed pass is logged and the loop keeps running, so one database
        error cannot stop the relay.
        """
        config = await self._container.get(Config)
        interval = config.require_float("events.outbox.interval_seconds")
        while True:
            try:
                async with self._container() as request:
                    relay = await request.get(OutboxRelay)
                    delivered = await relay.relay()
                    pruned = await self._prune_workflows(request)
                if delivered:
                    logger.info("outbox_relayed", delivered=delivered)
                if pruned:
                    logger.info("workflow_runs_pruned", count=pruned)
            except Exception:
                logger.exception("outbox_relay_pass_failed")
            await asyncio.sleep(interval)

    @staticmethod
    async def _prune_workflows(request: AsyncContainer) -> int:
        """Prune expired workflow records if the service is available."""
        try:
            workflows = await request.get(WorkflowManager)
        except (
            GraphMissingFactoryError,
            NoActiveFactoryError,
            NoContextValueError,
            NoFactoryError,
        ):
            return 0
        try:
            return int(await workflows.prune_expired())
        except Exception:
            logger.exception("workflow_retention_prune_failed")
            return 0

    async def _consume(self, queues: Sequence[str] | None, once: bool) -> None:
        """Reserve and process jobs for one worker slot.

        A failure while reserving or recording a job is logged and the slot
        keeps running, so one database error cannot stop every worker.
        """
        while True:
            try:
                snapshot = await self._queue.reserve(
                    queues=queues,
                    worker=self._worker_id,
                )
                if snapshot is None:
                    if once:
                        return
                    await asyncio.sleep(self._poll_interval)
                    continue
                await self._process(snapshot)
            except Exception:
                logger.exception("worker_slot_failed")
                if once:
                    return
                await asyncio.sleep(self._poll_interval)
                continue
            if once:
                return

    async def _process(self, snapshot: JobSnapshot) -> None:
        """Execute one reserved job, retrying or discarding on failure."""
        try:
            job_type = resolve_job(snapshot.name)
            job = job_type.from_payload(snapshot.payload)
            async with self._container() as request:
                dependencies = await JobResolver(request).dependencies(job)
                if snapshot.timeout is not None:
                    async with asyncio.timeout(snapshot.timeout):
                        await job.handle(**dependencies)
                else:
                    await job.handle(**dependencies)
        except Exception as exc:
            await self._fail(snapshot, exc)
        else:
            await self._queue.complete(snapshot.id)
            JOBS.labels(
                queue=snapshot.queue,
                job=snapshot.name,
                outcome="completed",
            ).inc()
            logger.info(
                "job_processed",
                job=snapshot.name,
                job_id=str(snapshot.id),
                attempts=snapshot.attempts,
            )
        finally:
            await self._maybe_collect_garbage()

    async def _maybe_collect_garbage(self) -> None:
        """Periodically collect cyclic garbage in this long-running worker."""
        self._jobs_processed += 1
        if self._jobs_processed % self._gc_every_jobs == 0:
            collected = await collect_garbage_async()
            logger.info(
                "garbage_collected",
                collected=collected,
                jobs=self._jobs_processed,
            )

    async def _fail(self, snapshot: JobSnapshot, exc: Exception) -> None:
        """Release a job for retry, or record it as failed.

        Permanent errors, such as an unknown job or model, are never retried.
        """
        if snapshot.attempts < snapshot.max_attempts and not isinstance(
            exc,
            PERMANENT_ERRORS,
        ):
            delay = snapshot.retry_delay()
            await self._queue.release(snapshot.id, delay=delay)
            JOBS.labels(
                queue=snapshot.queue,
                job=snapshot.name,
                outcome="released",
            ).inc()
            logger.warning(
                "job_released",
                job=snapshot.name,
                job_id=str(snapshot.id),
                attempts=snapshot.attempts,
                delay=delay,
            )
            return

        await self._queue.fail(snapshot, exc)
        JOBS.labels(
            queue=snapshot.queue, job=snapshot.name, outcome="failed"
        ).inc()
        report_error(exc)
        logger.error(
            "job_failed",
            job=snapshot.name,
            job_id=str(snapshot.id),
            attempts=snapshot.attempts,
            error=str(exc),
        )
