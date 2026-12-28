"""Tests for the queue worker."""

from __future__ import annotations

import asyncio
import contextlib
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, cast

from dishka import make_async_container
from sqlalchemy.ext.asyncio import AsyncSession
from structlog.testing import capture_logs

from ignite.app.contracts.workflow_manager import WorkflowManager
from ignite.app.events import OutboxRelay
from ignite.app.models.job import JobRecord
from ignite.app.queue.drivers import DatabaseQueue
from ignite.app.queue.job_repository import JobRepository
from ignite.app.queue.worker import QueueWorker
from tests.unit.fakes.barrier_recorder import BarrierRecorder
from tests.unit.fakes.concurrent_job import ConcurrentJob
from tests.unit.fakes.failing_job import FailingJob
from tests.unit.fakes.flaky_queue import FlakyQueue
from tests.unit.fakes.permanent_failure_job import PermanentFailureJob
from tests.unit.fakes.recorder import Recorder
from tests.unit.fakes.recording_job import RecordingJob
from tests.unit.fakes.slow_job import SlowJob
from tests.unit.fakes.worker_container import WorkerContainer

if TYPE_CHECKING:
    import pytest
    from dishka import AsyncContainer
    from sqlalchemy.ext.asyncio import AsyncEngine

    from ignite.app.jobs import Job


async def enqueue(engine: AsyncEngine, job: Job) -> Any:
    """Persist and commit ``job``."""
    async with AsyncSession(engine) as session:
        job_id = await JobRepository(session).push(job)
        await session.commit()
        return job_id


def build_worker(
    queue: DatabaseQueue,
    services: dict[type[Any], Any],
    *,
    concurrency: int = 2,
) -> QueueWorker:
    """Build a worker with a fake container."""
    container = cast("AsyncContainer", WorkerContainer(services))
    return QueueWorker(queue, container, concurrency=concurrency)


async def test_worker_processes_a_job(engine: AsyncEngine) -> None:
    """Reserve, execute and remove a successful job."""
    queue = DatabaseQueue(engine)
    recorder = Recorder()
    await enqueue(engine, RecordingJob(value="hello"))
    worker = build_worker(queue, {Recorder: recorder})

    with capture_logs() as logs:
        await worker.work(once=True)

    assert recorder.values == ["hello"]
    assert await queue.size() == 0
    assert logs[0]["event"] == "job_processed"
    assert logs[0]["job"] == RecordingJob.path()


async def test_worker_stops_when_the_queue_is_empty(
    engine: AsyncEngine,
) -> None:
    """Return immediately when there is nothing to process."""
    worker = build_worker(DatabaseQueue(engine), {})

    await worker.work(once=True)


async def test_worker_processes_jobs_concurrently(
    engine: AsyncEngine,
) -> None:
    """Run multiple jobs in parallel when concurrency allows it."""
    queue = DatabaseQueue(engine)
    recorder = BarrierRecorder()
    await enqueue(engine, ConcurrentJob(value="one"))
    await enqueue(engine, ConcurrentJob(value="two"))
    worker = build_worker(
        queue,
        {BarrierRecorder: recorder},
        concurrency=2,
    )

    await asyncio.wait_for(worker.work(once=True, concurrency=2), timeout=2)

    assert sorted(recorder.values) == ["one", "two"]


async def test_worker_retries_then_discards(engine: AsyncEngine) -> None:
    """Release a failed job until it exhausts its attempts."""
    queue = DatabaseQueue(engine)
    job_id = await enqueue(engine, FailingJob(value="hello"))
    worker = build_worker(queue, {Recorder: Recorder()})

    with capture_logs() as first:
        await worker.work(once=True)

    assert first[0]["event"] == "job_released"
    assert await queue.size() == 1
    async with AsyncSession(engine) as session:
        record = await session.get(JobRecord, job_id)
        assert record is not None
        assert record.attempts == 1
        assert record.reserved_at is None

    with capture_logs() as second:
        await worker.work(once=True)

    assert second[0]["event"] == "job_failed"
    assert await queue.size() == 0


async def test_worker_discards_jobs_that_time_out(
    engine: AsyncEngine,
) -> None:
    """Discard a job that exceeds its timeout."""
    queue = DatabaseQueue(engine)
    await enqueue(engine, SlowJob(value="slow"))
    worker = build_worker(queue, {Recorder: Recorder()})

    with capture_logs() as logs:
        await worker.work(once=True)

    assert logs[0]["event"] == "job_failed"
    assert await queue.size() == 0


async def test_worker_discards_unknown_jobs(engine: AsyncEngine) -> None:
    """Discard jobs whose class cannot be resolved."""
    queue = DatabaseQueue(engine)
    async with AsyncSession(engine) as session:
        session.add(
            JobRecord(
                queue="default",
                name="tests.unit.test_worker:Missing",
                payload={},
                attempts=0,
                max_attempts=1,
                available_at=datetime.now(UTC),
                backoff=[],
            ),
        )
        await session.commit()
    worker = build_worker(queue, {})

    with capture_logs() as logs:
        await worker.work(once=True)

    assert logs[0]["event"] == "job_failed"
    assert await queue.size() == 0


async def test_worker_polls_an_empty_queue_until_cancelled(
    engine: AsyncEngine,
) -> None:
    """Keep polling while no jobs are available."""
    container = cast("AsyncContainer", WorkerContainer({}))
    worker = QueueWorker(
        DatabaseQueue(engine),
        container,
        concurrency=1,
        poll_interval=0.01,
    )

    task = asyncio.create_task(worker.work())
    await asyncio.sleep(0.05)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task


async def test_worker_keeps_running_after_processing(
    engine: AsyncEngine,
) -> None:
    """Continually poll after processing a job."""
    recorder = Recorder()
    await enqueue(engine, RecordingJob(value="hello"))
    worker = QueueWorker(
        DatabaseQueue(engine),
        cast("AsyncContainer", WorkerContainer({Recorder: recorder})),
        concurrency=1,
        poll_interval=0.01,
    )

    task = asyncio.create_task(worker.work())
    for _ in range(100):
        if recorder.values:
            break
        await asyncio.sleep(0.01)
    # Let the worker finish the job and loop back to polling.
    await asyncio.sleep(0.05)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task

    assert recorder.values == ["hello"]


async def test_worker_collects_garbage_periodically(
    engine: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Collect garbage after the configured number of jobs."""
    calls: list[int] = []

    async def fake_collect() -> int:
        calls.append(1)
        return 7

    monkeypatch.setattr(
        "ignite.app.queue.worker.collect_garbage_async",
        fake_collect,
    )
    recorder = Recorder()
    await enqueue(engine, RecordingJob(value="hello"))
    worker = QueueWorker(
        DatabaseQueue(engine),
        cast("AsyncContainer", WorkerContainer({Recorder: recorder})),
        concurrency=1,
        gc_every_jobs=1,
    )

    await worker.work(once=True)

    assert recorder.values == ["hello"]
    assert calls == [1]


async def test_permanent_errors_are_not_retried(engine: AsyncEngine) -> None:
    """Record a permanently failing job at once instead of retrying it."""
    queue = DatabaseQueue(engine)
    await enqueue(engine, PermanentFailureJob(value="hello"))
    worker = build_worker(queue, {Recorder: Recorder()})

    await worker.work(once=True)

    assert await queue.size() == 0
    assert await queue.failed_size() == 1


async def test_worker_slot_survives_a_reservation_failure(
    engine: AsyncEngine,
) -> None:
    """Keep processing after a database error while reserving a job."""
    queue = FlakyQueue(engine)
    recorder = Recorder()
    await enqueue(engine, RecordingJob(value="hello"))
    container = cast("AsyncContainer", WorkerContainer({Recorder: recorder}))
    worker = QueueWorker(queue, container, concurrency=1, poll_interval=0.01)

    with contextlib.suppress(TimeoutError):
        await asyncio.wait_for(worker.work(), timeout=1)

    assert recorder.values == ["hello"]


async def test_worker_fails_permanently_when_a_dependency_is_missing(
    engine: AsyncEngine,
) -> None:
    """Record a job whose dependencies cannot be resolved without retrying."""
    queue = DatabaseQueue(engine)
    await enqueue(engine, FailingJob(value="hello"))
    worker = QueueWorker(queue, make_async_container())

    await worker.work(once=True)

    assert await queue.size() == 0
    assert await queue.failed_size() == 1


async def test_worker_relays_stored_events_while_it_runs(
    engine: AsyncEngine,
) -> None:
    """Deliver events no request delivered, on the configured interval."""

    class CountingRelay:
        passes = 0

        async def relay(self) -> int:
            CountingRelay.passes += 1
            return 1

    class CountingWorkflowManager:
        pruned_passes = 0

        async def prune_expired(self) -> int:
            CountingWorkflowManager.pruned_passes += 1
            return 2

    worker = QueueWorker(
        DatabaseQueue(engine),
        cast(
            "AsyncContainer",
            WorkerContainer(
                {
                    OutboxRelay: CountingRelay(),
                    WorkflowManager: CountingWorkflowManager(),
                },
            ),
        ),
        concurrency=1,
        poll_interval=0.01,
    )

    task = asyncio.create_task(worker.work())
    for _ in range(100):
        if CountingRelay.passes >= 2:
            break
        await asyncio.sleep(0.01)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task

    assert CountingRelay.passes >= 2
    assert CountingWorkflowManager.pruned_passes >= 2


async def test_worker_logs_when_workflow_pruning_fails(
    engine: AsyncEngine,
) -> None:
    """Log an exception when the workflow prune pass fails."""

    class FailingWorkflowManager:
        async def prune_expired(self) -> int:
            message = "database error during prune"
            raise RuntimeError(message)

    class CountingRelay:
        passes = 0

        async def relay(self) -> int:
            CountingRelay.passes += 1
            return 0

    worker = QueueWorker(
        DatabaseQueue(engine),
        cast(
            "AsyncContainer",
            WorkerContainer(
                {
                    OutboxRelay: CountingRelay(),
                    WorkflowManager: FailingWorkflowManager(),
                },
            ),
        ),
        concurrency=1,
        poll_interval=0.01,
    )

    with capture_logs() as logs:
        task = asyncio.create_task(worker.work())
        for _ in range(100):
            if CountingRelay.passes >= 1:
                break
            await asyncio.sleep(0.01)
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    assert any(
        log.get("event") == "workflow_retention_prune_failed" for log in logs
    )


async def test_worker_relay_survives_a_failed_pass(engine: AsyncEngine) -> None:
    """Keep relaying after a pass raises."""

    class FlakyRelay:
        passes = 0

        async def relay(self) -> int:
            FlakyRelay.passes += 1
            if FlakyRelay.passes == 1:
                message = "database down"
                raise RuntimeError(message)
            return 0

    worker = QueueWorker(
        DatabaseQueue(engine),
        cast("AsyncContainer", WorkerContainer({OutboxRelay: FlakyRelay()})),
        concurrency=1,
        poll_interval=0.01,
    )

    task = asyncio.create_task(worker.work())
    for _ in range(100):
        if FlakyRelay.passes >= 2:
            break
        await asyncio.sleep(0.01)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task

    assert FlakyRelay.passes >= 2


async def test_worker_does_not_relay_in_once_mode(engine: AsyncEngine) -> None:
    """Leave the relay to long-running workers."""

    class NeverRelay:
        async def relay(self) -> int:
            message = "relay must not run"
            raise AssertionError(message)

    worker = QueueWorker(
        DatabaseQueue(engine),
        cast("AsyncContainer", WorkerContainer({OutboxRelay: NeverRelay()})),
        concurrency=1,
        poll_interval=0.01,
    )

    await worker.work(once=True)
