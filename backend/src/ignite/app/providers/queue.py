"""Queue service provider.

This module implements the queue service provider.
"""

from dishka import AsyncContainer, Provider, Scope
from sqlalchemy.ext.asyncio import AsyncEngine

from ignite.app.contracts.job_dispatcher import JobDispatcher
from ignite.app.exceptions.invalid_config_error import InvalidConfigError
from ignite.app.jobs.registry import longest_job_timeout
from ignite.app.queue.dispatcher import QueueDispatcher
from ignite.app.queue.drivers import DatabaseQueue
from ignite.app.queue.job_repository import JobRepository
from ignite.app.queue.worker import QueueWorker
from ignite.app.support.repository import Config


class QueueServiceProvider(Provider):
    """Bind job persistence, dispatching and worker execution.

    Job persistence, dispatching, and worker execution are bound
    into the container.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(JobRepository, scope=Scope.REQUEST)
        self.provide(self.job_dispatcher, scope=Scope.REQUEST)
        self.provide(self.queue, scope=Scope.APP)
        self.provide(self.worker, scope=Scope.APP)

    def job_dispatcher(self, jobs: JobRepository) -> JobDispatcher:
        """Expose queued dispatch through its contract.

        Args:
            jobs: Jobs to dispatch.

        Returns:
            Queued dispatch through its contract.
        """
        return QueueDispatcher(jobs)

    def queue(self, engine: AsyncEngine, config: Config) -> DatabaseQueue:
        """Create the worker-side database queue.

        Args:
            engine: Async database engine.
            config: Application configuration.

        Returns:
            The worker-side database queue.

        Raises:
            InvalidConfigError: When ``queue.retry_after`` is not longer than
                the longest job timeout.
        """
        retry_after = config.require_float("queue.retry_after")
        longest = longest_job_timeout()
        if retry_after <= longest:
            raise InvalidConfigError(
                key="queue.retry_after",
                reason=(
                    f"must be longer than the longest job timeout "
                    f"({longest:g}s), or a job still running is reclaimed "
                    "and runs twice."
                ),
            )
        return DatabaseQueue(engine, retry_after=retry_after)

    def worker(
        self,
        queue: DatabaseQueue,
        container: AsyncContainer,
        config: Config,
    ) -> QueueWorker:
        """Create the queue worker using configured concurrency.

        Args:
            queue: Name of the queue.
            container: Dishka container.
            config: Application configuration.

        Returns:
            The queue worker using configured concurrency.
        """
        return QueueWorker(
            queue,
            container,
            concurrency=config.require_int("queue.concurrency"),
            poll_interval=config.require_float("queue.poll_interval"),
            gc_every_jobs=config.require_int("queue.gc_every_jobs"),
        )
