"""AI workflow service.

This module implements the AI workflow service.
"""

# LangGraph compiled-graph types are partially unknown under strict mode.

from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from langchain_core.callbacks import UsageMetadataCallbackHandler

from ignite.app.ai.graph import build_workflow_graph
from ignite.app.contracts.chat_model_factory import (
    ChatModelFactory,
)
from ignite.app.contracts.workflow_manager import WorkflowManager
from ignite.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from ignite.app.contracts.workflow_runner import WorkflowRunner
from ignite.app.enums.workflow_run_status import WorkflowRunStatus
from ignite.app.exceptions.workflow_run_not_found_error import (
    WorkflowRunNotFoundError,
)
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.pagination.page import Page
from ignite.app.support.lookup import require_found


class WorkflowService(WorkflowRunner, WorkflowManager):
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

    async def find(self, run_id: UUID) -> WorkflowRunRecord | None:
        """Return the run with ``run_id`` or ``None``.

        Args:
            run_id: Identifier of the workflow run.

        Returns:
            The run with ``run_id`` or ``None``.
        """
        return await self._runs.find(run_id)

    async def for_user(
        self,
        user_id: int,
        page: Page | None = None,
    ) -> Sequence[WorkflowRunRecord]:
        """Return the runs that ``user_id`` started, newest first.

        Args:
            user_id: Identifier of the user who owns the runs.
            page: Window to return, or ``None`` for every run.

        Returns:
            The runs started by ``user_id``, newest first.
        """
        return await self._runs.for_user(user_id, page)

    async def find_by_idempotency_key(
        self,
        user_id: int,
        key: str,
    ) -> WorkflowRunRecord | None:
        """Return the run that ``user_id`` stored under ``key``, or ``None``.

        Args:
            user_id: Identifier of the user who owns the run.
            key: Idempotency key supplied with the request.

        Returns:
            The run stored under ``key``, or ``None``.
        """
        return await self._runs.find_by_idempotency_key(user_id, key)

    async def tokens_since(self, user_id: int, since: datetime) -> int:
        """Return the tokens ``user_id``'s runs used since ``since``.

        Args:
            user_id: Identifier of the user who owns the runs.
            since: Only runs created at or after this moment are counted.

        Returns:
            The input and output tokens recorded on those runs.
        """
        return await self._runs.tokens_since(user_id, since)

    async def reserve(
        self,
        *,
        user_id: int,
        prompt: str,
        model: str,
        idempotency_key: str | None = None,
    ) -> tuple[WorkflowRunRecord, bool]:
        """Record a queued run, or return the run stored under its key.

        Args:
            user_id: Identifier of the user starting the run.
            prompt: Prompt text sent to the model.
            model: Catalog model that will run the workflow.
            idempotency_key: Client key making repeated requests idempotent.

        Returns:
            The recorded run, and whether this call created it.
        """
        return await self._runs.add_or_find(
            WorkflowRunRecord(
                id=uuid4(),
                user_id=user_id,
                status=WorkflowRunStatus.QUEUED,
                model=model,
                prompt=prompt,
                idempotency_key=idempotency_key,
            ),
        )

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
        usage = UsageMetadataCallbackHandler()
        try:
            graph: Any = build_workflow_graph(
                self._models.create(model, owner=record.user_id),
            )
            result: dict[str, Any] = await graph.ainvoke(
                {"prompt": prompt, "response": ""},
                config={"callbacks": [usage]},
            )
        except BaseException as exc:
            record.status = WorkflowRunStatus.FAILED
            record.error = f"{type(exc).__name__}: {exc}"
            _record_usage(record, usage)
            await self._runs.save(record)
            raise

        response = str(result["response"])
        record.response = response
        _record_usage(record, usage)
        record.status = WorkflowRunStatus.COMPLETED
        await self._runs.save(record)
        return response


def _record_usage(
    record: WorkflowRunRecord,
    usage: UsageMetadataCallbackHandler,
) -> None:
    """Store the tokens the model reported for the run on ``record``.

    A run answered from the cache never calls the model, so it records zero.

    Args:
        record: Workflow run being recorded.
        usage: Callback handler that collected the model's usage.
    """
    totals = usage.usage_metadata.values()
    record.input_tokens = sum(item.get("input_tokens", 0) for item in totals)
    record.output_tokens = sum(item.get("output_tokens", 0) for item in totals)
