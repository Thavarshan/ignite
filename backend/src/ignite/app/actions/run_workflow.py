"""Run workflow action.

This module implements the run workflow action.
"""

from uuid import UUID

from ignite.app.ai.model_catalog import ModelCatalog
from ignite.app.contracts.job_dispatcher import (
    JobDispatcher,
)
from ignite.app.contracts.workflow_manager import WorkflowManager
from ignite.app.jobs.run_workflow import RunWorkflowJob


class RunWorkflowAction:
    """Queue an AI workflow run from values supplied by any delivery layer.

    Attributes:
        jobs: Jobs to dispatch.
        workflows: Workflow manager that records runs.
        catalog: Model catalog used to validate requested models.
    """

    def __init__(
        self,
        jobs: JobDispatcher,
        workflows: WorkflowManager,
        catalog: ModelCatalog,
    ) -> None:
        """Store the job dispatcher, workflow manager and model catalog.

        Args:
            jobs: Jobs to dispatch.
            workflows: Workflow manager that records runs.
            catalog: Model catalog used to validate requested models.
        """
        self.jobs: JobDispatcher = jobs
        self.workflows: WorkflowManager = workflows
        self.catalog: ModelCatalog = catalog

    async def execute(
        self,
        *,
        prompt: str,
        model: str | None = None,
        user_id: int,
        idempotency_key: str | None = None,
    ) -> UUID:
        """Record and queue the workflow, returning its run identifier.

        A repeated ``idempotency_key`` for the same user returns the run that
        the first request created, without queuing a second job.

        Args:
            prompt: Prompt text sent to the model.
            model: Model name.
            user_id: Identifier of the user.
            idempotency_key: Client key making repeated requests idempotent.

        Returns:
            The identifier of the new or previously created run.
        """
        model_id = self.catalog.resolve(model)
        record, created = await self.workflows.reserve(
            user_id=user_id,
            prompt=prompt,
            model=model_id,
            idempotency_key=idempotency_key,
        )
        if created:
            await self.jobs.dispatch(
                RunWorkflowJob(
                    prompt=prompt,
                    model=model_id,
                    run_id=record.id,
                    user_id=user_id,
                ),
            )
        return record.id
