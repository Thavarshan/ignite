"""AI workflow service.

This module implements the AI workflow service.
"""

# LangGraph compiled-graph types are partially unknown under strict mode.

from collections.abc import Sequence
from datetime import UTC, datetime
from time import monotonic
from typing import Any, cast
from uuid import UUID, uuid4

from langchain_core.callbacks import UsageMetadataCallbackHandler
from langgraph.errors import NodeCancelledError

from ignite.app.ai.security.ai_safety import AiSafety
from ignite.app.ai.workflows.workflow_graph import build_workflow_graph
from ignite.app.contracts.chat_model_factory import (
    ChatModelFactory,
)
from ignite.app.contracts.workflow_manager import WorkflowManager
from ignite.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from ignite.app.contracts.workflow_runner import WorkflowRunner
from ignite.app.enums.workflow_purpose import WorkflowPurpose
from ignite.app.enums.workflow_run_status import WorkflowRunStatus
from ignite.app.exceptions import (
    AIExecutionError,
    InvalidWorkflowRunTransitionError,
)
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
        safety: AiSafety | None = None,
    ) -> None:
        """Store the chat model factory and run store.

        Args:
            models: Chat model factory supplied by the caller.
            runs: Workflow run repository.
            safety: Safety and retention controls; defaults apply when omitted.
        """
        self._models = models
        self._runs = runs
        self._safety = safety or AiSafety()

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
        scope: str = "prompt",
    ) -> WorkflowRunRecord | None:
        """Return the run that ``user_id`` stored under ``key``, or ``None``.

        Args:
            user_id: Identifier of the user who owns the run.
            key: Idempotency key supplied with the request.
            scope: Operation and resource context for the key.

        Returns:
            The run stored under ``key``, or ``None``.
        """
        return await self._runs.find_by_idempotency_key(user_id, key, scope)

    async def for_ticket(
        self,
        ticket_id: int,
    ) -> Sequence[WorkflowRunRecord]:
        """Return workflow history attached to a ticket.

        Args:
            ticket_id: Support ticket identifier.

        Returns:
            Runs associated with the ticket.
        """
        return await self._runs.for_ticket(ticket_id)

    async def tokens_since(self, user_id: int, since: datetime) -> int:
        """Return the tokens ``user_id``'s runs used since ``since``.

        Args:
            user_id: Identifier of the user who owns the runs.
            since: Only runs created at or after this moment are counted.

        Returns:
            The input and output tokens recorded on those runs.
        """
        return await self._runs.tokens_since(user_id, since)

    async def reserve(  # noqa: PLR0913
        self,
        *,
        user_id: int,
        prompt: str,
        model: str,
        provider: str | None = None,
        purpose: str = WorkflowPurpose.PROMPT,
        input_data: dict[str, object] | None = None,
        ticket_id: int | None = None,
        conversation_id: int | None = None,
        prompt_version: str = "1",
        idempotency_scope: str = "prompt",
        idempotency_key: str | None = None,
    ) -> tuple[WorkflowRunRecord, bool]:
        """Record a queued run, or return the run stored under its key.

        Args:
            user_id: Identifier of the user starting the run.
            prompt: Prompt text sent to the model.
            model: Catalog model that will run the workflow.
            provider: Provider selected for the catalog model.
            purpose: Operation performed by the workflow.
            input_data: Structured input attached to the run.
            ticket_id: Optional support ticket context.
            conversation_id: Optional private conversation context.
            prompt_version: Prompt/template contract version.
            idempotency_scope: Operation and resource scope of the key.
            idempotency_key: Client key making repeated requests idempotent.

        Returns:
            The recorded run, and whether this call created it.
        """
        prompt = self._safety.prepare_input(prompt)
        return await self._runs.add_or_find(
            WorkflowRunRecord(
                id=uuid4(),
                user_id=user_id,
                status=WorkflowRunStatus.QUEUED,
                model=model,
                provider=provider,
                purpose=WorkflowPurpose(purpose).value,
                prompt_version=prompt_version,
                prompt=prompt,
                input_data=cast(
                    "dict[str, object]",
                    self._safety.redact_data(input_data or {}),
                ),
                ticket_id=ticket_id,
                conversation_id=conversation_id,
                idempotency_scope=idempotency_scope,
                idempotency_key=idempotency_key,
                correlation_id=uuid4(),
            ),
        )

    async def record_job(self, run_id: UUID, job_id: UUID) -> None:
        """Persist the queue job correlation identifier.

        Args:
            run_id: Workflow run identifier.
            job_id: Queue job identifier.
        """
        record = require_found(
            await self._runs.find(run_id),
            lambda: WorkflowRunNotFoundError(str(run_id)),
        )
        record.job_id = job_id
        await self._runs.save(record)

    async def cancel(
        self,
        run_id: UUID,
        *,
        user_id: int,
    ) -> WorkflowRunRecord:
        """Cancel a queued run, leaving active or terminal runs unchanged.

        Args:
            run_id: Workflow run identifier.
            user_id: User who owns the run.

        Returns:
            The run after cancellation.
        """
        record = require_found(
            await self._runs.find(run_id),
            lambda: WorkflowRunNotFoundError(str(run_id)),
        )
        if record.user_id != user_id:
            raise WorkflowRunNotFoundError(str(run_id))
        if record.status != WorkflowRunStatus.QUEUED:
            raise InvalidWorkflowRunTransitionError(record.status, "cancelled")
        cancelled = await self._runs.cancel_queued(
            run_id,
            user_id=user_id,
            cancelled_at=datetime.now(UTC),
        )
        if cancelled is not None:
            return cancelled
        current = require_found(
            await self._runs.find(run_id),
            lambda: WorkflowRunNotFoundError(str(run_id)),
        )
        raise InvalidWorkflowRunTransitionError(current.status, "cancelled")

    async def prune_expired(self) -> int:
        """Delete workflow records beyond their configured retention age.

        Returns:
            The number of deleted records.
        """
        return await self._runs.prune_older_than(self._safety.retention_days)

    async def run(
        self,
        *,
        run_id: UUID,
        user_id: int | None = None,
    ) -> str:
        """Run the prompt saved on the owned record and persist its outcome.

        A run that already completed returns its stored response without
        calling the model again. A run cancelled by a job timeout is recorded
        as failed before the cancellation propagates.

        Args:
            run_id: Identifier of the workflow run.
            user_id: Expected owner from the queued job, when supplied.

        Returns:
            The validated and redacted model response.
        """
        record = require_found(
            await self._runs.find(run_id),
            lambda: WorkflowRunNotFoundError(str(run_id)),
        )
        if user_id is not None and record.user_id != user_id:
            raise WorkflowRunNotFoundError(str(run_id))
        if record.status == WorkflowRunStatus.COMPLETED:
            return self._safety.prepare_output(record.response or "")
        if record.status == WorkflowRunStatus.CANCELLED:
            return ""
        if record.status == WorkflowRunStatus.RUNNING:
            await self._mark_interrupted(record)
            return ""
        execution = await self._claim_for_execution(record)
        if execution is None:
            return ""
        record, started = execution
        return await self._execute_attempt(record, started)

    async def _execute_attempt(
        self,
        record: WorkflowRunRecord,
        started: float,
    ) -> str:
        """Run and persist one graph attempt.

        Args:
            record: Run atomically claimed by this worker.
            started: Monotonic timestamp of the attempt start.

        Returns:
            Validated and redacted model output.
        """
        usage = UsageMetadataCallbackHandler()
        try:
            graph: Any = build_workflow_graph(
                self._models.create(record.model, owner=record.user_id),
            )
            result: dict[str, Any] = await graph.ainvoke(
                {"prompt": record.prompt, "response": ""},
                config={
                    "callbacks": [usage],
                    "run_id": record.execution_id,
                    "metadata": {
                        "correlation_id": str(
                            record.correlation_id or record.id,
                        ),
                        "workflow_run_id": str(record.id),
                    },
                },
            )
        except BaseException as exc:
            await self._mark_failed(record, usage, started=started)
            if isinstance(exc, NodeCancelledError):
                raise
            if isinstance(exc, Exception):
                raise AIExecutionError from None
            raise

        try:
            response = self._safety.prepare_output(result["response"])
        except Exception:
            await self._mark_failed(record, usage, started=started)
            raise AIExecutionError from None
        record.response = response
        record.output_data = {"text": response}
        _record_usage(record, usage)
        record.status = WorkflowRunStatus.COMPLETED
        record.error = None
        record.error_code = None
        record.finished_at = datetime.now(UTC)
        record.duration_ms = max(0, int((monotonic() - started) * 1000))
        await self._runs.save(record)
        return response

    async def _claim_for_execution(
        self,
        record: WorkflowRunRecord,
    ) -> tuple[WorkflowRunRecord, float] | None:
        """Claim a run for one attempt, returning ``None`` on a lost race.

        Args:
            record: Queued or failed workflow run.

        Returns:
            Claimed run and its monotonic start time, or ``None`` when another
            worker or cancellation changed the state first.
        """
        started_at = datetime.now(UTC)
        claimed = await self._runs.claim(
            record.id,
            execution_id=uuid4(),
            started_at=started_at,
        )
        if claimed is not None:
            return claimed, monotonic()
        latest = require_found(
            await self._runs.find(record.id),
            lambda: WorkflowRunNotFoundError(str(record.id)),
        )
        if latest.status in (
            WorkflowRunStatus.CANCELLED,
            WorkflowRunStatus.RUNNING,
        ):
            return None
        raise InvalidWorkflowRunTransitionError(latest.status, "executed")

    async def _mark_interrupted(self, record: WorkflowRunRecord) -> None:
        """Record a stale running attempt without risking duplicate billing.

        Args:
            record: Run left in ``running`` by a worker that stopped.
        """
        record.status = WorkflowRunStatus.FAILED
        record.error = (
            "Interrupted: the worker stopped before the run finished. "
            "Submit the prompt again to retry."
        )
        record.error_code = "worker_interrupted"
        record.finished_at = datetime.now(UTC)
        await self._runs.save(record)

    async def _mark_failed(
        self,
        record: WorkflowRunRecord,
        usage: UsageMetadataCallbackHandler,
        *,
        started: float,
    ) -> None:
        """Persist a failed run with sanitized diagnostics and usage.

        Args:
            record: Run being marked failed.
            usage: Token usage captured before failure.
            started: Monotonic timestamp of the current attempt start.
        """
        record.status = WorkflowRunStatus.FAILED
        record.error = "AI workflow failed."
        record.error_code = "ai_execution_failed"
        record.finished_at = datetime.now(UTC)
        record.duration_ms = max(0, int((monotonic() - started) * 1000))
        _record_usage(record, usage)
        await self._runs.save(record)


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
