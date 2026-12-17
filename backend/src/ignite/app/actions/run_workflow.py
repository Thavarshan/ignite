"""Run workflow action.

This module implements the run workflow action.
"""

from uuid import UUID, uuid4

from ignite.app.ai.model_catalog import ModelCatalog
from ignite.app.contracts.job_dispatcher import (
    JobDispatcher,
)
from ignite.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from ignite.app.enums.workflow_run_status import WorkflowRunStatus
from ignite.app.exceptions import InvalidModelError
from ignite.app.jobs.run_workflow import RunWorkflowJob
from ignite.app.models.workflow_run import WorkflowRunRecord


class RunWorkflowAction:
    """Queue an AI workflow run from values supplied by any delivery layer.

    Attributes:
        jobs: Jobs to dispatch.
        runs: Workflow run repository.
    """

    def __init__(
        self,
        jobs: JobDispatcher,
        runs: WorkflowRunRepository,
        catalog: ModelCatalog,
    ) -> None:
        """Store the job dispatcher, run repository and model catalog.

        Args:
            jobs: Jobs to dispatch.
            runs: Workflow run repository.
            catalog: Model catalog used to validate requested models.
        """
        self.jobs: JobDispatcher = jobs
        self.runs: WorkflowRunRepository = runs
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
        model_id = self._resolve_model(model)
        record, created = await self.runs.add_or_find(
            WorkflowRunRecord(
                id=uuid4(),
                user_id=user_id,
                status=WorkflowRunStatus.QUEUED,
                model=model_id,
                prompt=prompt,
                idempotency_key=idempotency_key,
            ),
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

    def _resolve_model(self, model: str | None) -> str:
        """Return the catalog model requested, or the default when omitted.

        Args:
            model: Requested model name, or ``None`` for the default.

        Returns:
            The catalog model that will run the workflow.

        Raises:
            InvalidModelError: When the model is missing from the catalog.
        """
        requested = model if model is not None else self.catalog.default
        available = {entry.id for entry in self.catalog.all()}
        if requested is None or requested not in available:
            raise InvalidModelError(requested or "")
        return requested
