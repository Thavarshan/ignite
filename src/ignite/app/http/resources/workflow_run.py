"""Workflow run resource.

This module implements the workflow run resource.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003
from typing import TYPE_CHECKING
from uuid import UUID  # noqa: TC003

from pydantic import BaseModel

if TYPE_CHECKING:
    from ignite.app.models.workflow_run import WorkflowRunRecord


class WorkflowRunResource(BaseModel):
    """Serialised workflow run.

    Attributes:
        run_id: Identifier of the workflow run.
        status: Status.
        prompt: Prompt text sent to the model.
        model: Model name.
        response: Response.
        error: Error factory or exception instance.
        input_tokens: Prompt tokens the model billed for the run.
        output_tokens: Completion tokens the model billed for the run.
        purpose: Operation performed by the workflow.
        provider: Selected provider.
        ticket_id: Associated ticket, when present.
        conversation_id: Associated private conversation, when present.
        input_data: Redacted structured inputs.
        output_data: Redacted structured result.
        correlation_id: Stable correlation identifier.
        job_id: Queue job identifier.
        execution_id: Current or most recent graph execution identifier.
        prompt_version: Prompt/template version.
        started_at: Most recent execution start time.
        finished_at: Most recent terminal time.
        duration_ms: Most recent execution duration.
        attempt_count: Number of workflow attempts.
        error_code: Safe structured failure code.
    """

    run_id: str
    status: str | None = None
    prompt: str | None = None
    model: str | None = None
    response: str | None = None
    error: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    purpose: str | None = None
    provider: str | None = None
    ticket_id: int | None = None
    conversation_id: int | None = None
    input_data: dict[str, object] | None = None
    output_data: dict[str, object] | None = None
    correlation_id: UUID | None = None
    job_id: UUID | None = None
    execution_id: UUID | None = None
    prompt_version: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_ms: int | None = None
    attempt_count: int | None = None
    error_code: str | None = None

    @classmethod
    def from_record(cls, record: WorkflowRunRecord) -> WorkflowRunResource:
        """Serialise a workflow run record.

        Args:
            record: Workflow run record.

        Returns:
            The serialised workflow run.
        """
        return cls(
            run_id=str(record.id),
            status=record.status,
            prompt=record.prompt,
            model=record.model,
            response=record.response,
            error=record.error,
            input_tokens=record.input_tokens,
            output_tokens=record.output_tokens,
            purpose=record.purpose,
            provider=record.provider,
            ticket_id=record.ticket_id,
            conversation_id=record.conversation_id,
            input_data=record.input_data,
            output_data=record.output_data,
            correlation_id=record.correlation_id,
            job_id=record.job_id,
            execution_id=record.execution_id,
            prompt_version=record.prompt_version,
            started_at=record.started_at,
            finished_at=record.finished_at,
            duration_ms=record.duration_ms,
            attempt_count=record.attempt_count,
            error_code=record.error_code,
        )
