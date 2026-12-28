"""Run workflow job.

This module implements the run workflow job.
"""

from uuid import UUID

import structlog

from ignite.app.contracts.workflow_runner import WorkflowRunner
from ignite.app.enums.queue import Queue
from ignite.app.jobs.job import Job

logger = structlog.get_logger(__name__)


class RunWorkflowJob(Job):
    """Run an AI workflow for a prompt in the background.

    Attributes:
        run_id: Identifier of the workflow run.
        user_id: Identifier of the user.
        correlation_id: Stable trace identifier for workflow logs.
    """

    queue = Queue.AI
    tries = 2
    backoff = (10.0, 60.0)
    timeout = 120.0

    run_id: UUID
    user_id: int
    correlation_id: UUID | None = None

    async def handle(
        self,
        workflows: WorkflowRunner,
    ) -> None:
        """Run the workflow and log the response size.

        Args:
            workflows: Workflow runner supplied by the caller.
        """
        response = await workflows.run(
            run_id=self.run_id,
            user_id=self.user_id,
        )
        logger.info(
            "workflow_completed",
            workflow_run_id=str(self.run_id),
            correlation_id=str(self.correlation_id or self.run_id),
            response_chars=len(response),
        )
