"""AI workflow service.

This module implements the AI workflow service.
"""

# LangGraph compiled-graph types are partially unknown under strict mode.

from typing import Any
from uuid import UUID

from ignite.app.ai.graph import build_workflow_graph
from ignite.app.contracts.chat_model_factory import (
    ChatModelFactory,
)
from ignite.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from ignite.app.contracts.workflow_runner import WorkflowRunner
from ignite.app.enums.workflow_run_status import WorkflowRunStatus
from ignite.app.exceptions.workflow_run_not_found_error import (
    WorkflowRunNotFoundError,
)
from ignite.app.support.lookup import require_found


class WorkflowService(WorkflowRunner):
    """Run LangGraph workflows backed by configured chat models.

    Attributes:
        _models: Chat model factory supplied by the caller.
        _runs: Workflow run repository.
    """

    def __init__(
        self,
        models: ChatModelFactory,
        runs: WorkflowRunRepository,
    ) -> None:
        """Store the chat model factory and run store.

        Args:
            models: Chat model factory supplied by the caller.
            runs: Workflow run repository.
        """
        self._models = models
        self._runs = runs

    async def run(
        self,
        *,
        prompt: str,
        model: str | None = None,
        run_id: UUID,
    ) -> str:
        """Run the workflow graph for ``prompt`` and persist its outcome.

        A run that already completed returns its stored response without
        calling the model again. A run cancelled by a job timeout is recorded
        as failed before the cancellation propagates.

        Args:
            prompt: Prompt text sent to the model.
            model: Model name.
            run_id: Identifier of the workflow run.

        Returns:
            The workflow graph for ``prompt`` and persist its outcome.
        """
        record = require_found(
            await self._runs.find(run_id),
            lambda: WorkflowRunNotFoundError(str(run_id)),
        )
        if record.status == WorkflowRunStatus.COMPLETED:
            return record.response or ""
        if record.status == WorkflowRunStatus.RUNNING:
            # Reservations are reclaimed only after retry_after, which exceeds
            # every job timeout, so a run still marked running belongs to an
            # attempt whose worker died. Calling the model again could bill
            # twice, so the run is recorded as interrupted instead.
            record.status = WorkflowRunStatus.FAILED
            record.error = (
                "Interrupted: the worker stopped before the run finished. "
                "Submit the prompt again to retry."
            )
            await self._runs.save(record)
            return ""
        record.status = WorkflowRunStatus.RUNNING
        record.error = None
        await self._runs.save(record)
        try:
            graph: Any = build_workflow_graph(
                self._models.create(model, owner=record.user_id),
            )
            result: dict[str, Any] = await graph.ainvoke(
                {"prompt": prompt, "response": ""},
            )
        except BaseException as exc:
            record.status = WorkflowRunStatus.FAILED
            record.error = f"{type(exc).__name__}: {exc}"
            await self._runs.save(record)
            raise

        response = str(result["response"])
        record.response = response
        record.status = WorkflowRunStatus.COMPLETED
        await self._runs.save(record)
        return response
