"""Workflow run resource.

This module implements the workflow run resource.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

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
    """

    run_id: str
    status: str | None = None
    prompt: str | None = None
    model: str | None = None
    response: str | None = None
    error: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None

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
        )
