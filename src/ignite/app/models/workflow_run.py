"""Workflow run model.

This module implements the workflow run model.
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from ignite.app.concerns import HasTimestamps
from ignite.app.enums.workflow_purpose import WorkflowPurpose
from ignite.app.enums.workflow_run_status import WorkflowRunStatus
from ignite.database import Base


class WorkflowRunRecord(HasTimestamps, Base):
    """A persisted AI workflow run and its outcome.

    Attributes:
        id: Mapped supplied by the caller.
        user_id: Identifier of the user.
        status: Mapped supplied by the caller.
        model: Model name.
        prompt: Prompt text sent to the model.
        response: Mapped supplied by the caller.
        error: Error factory or exception instance.
        idempotency_key: Client key that makes retries return this run.
        input_tokens: Prompt tokens the model billed for this run.
        output_tokens: Completion tokens the model billed for this run.
        purpose: Operation performed by the workflow.
        input_data: Safe structured inputs supplied with the prompt.
        output_data: Safe structured workflow result.
        provider: Provider selected from the model catalog.
        ticket_id: Optional support ticket context.
        conversation_id: Optional private ticket conversation context.
        correlation_id: Stable identifier shared across execution records.
        job_id: Queue job associated with this run.
        execution_id: Identifier of the current graph execution attempt.
        started_at: Time the current attempt began.
        finished_at: Time the current attempt reached a terminal state.
        duration_ms: Elapsed execution time for the last attempt.
        attempt_count: Number of workflow execution attempts.
        prompt_version: Version of the prompt/template contract.
        error_code: Safe machine-readable failure category.
        cancelled_at: Time the queued run was cancelled.
    """

    __tablename__ = "workflow_runs"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_scope",
            "idempotency_key",
            name="uq_workflow_runs_user_scope_idempotency_key",
        ),
        UniqueConstraint(
            "correlation_id",
            name="uq_workflow_runs_correlation_id",
        ),
        Index("ix_workflow_runs_user_id_created_at", "user_id", "created_at"),
        Index("ix_workflow_runs_created_at", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        default=WorkflowRunStatus.QUEUED,
    )
    model: Mapped[str | None] = mapped_column(String(255), default=None)
    provider: Mapped[str | None] = mapped_column(String(100), default=None)
    purpose: Mapped[str] = mapped_column(
        String(64),
        default=WorkflowPurpose.PROMPT,
        server_default=WorkflowPurpose.PROMPT.value,
    )
    prompt_version: Mapped[str] = mapped_column(
        String(64),
        default="1",
        server_default="1",
    )
    prompt: Mapped[str] = mapped_column(Text)
    input_data: Mapped[dict[str, object]] = mapped_column(
        JSON,
        default=dict,
    )
    response: Mapped[str | None] = mapped_column(Text, default=None)
    output_data: Mapped[dict[str, object] | None] = mapped_column(
        JSON,
        default=None,
    )
    error: Mapped[str | None] = mapped_column(Text, default=None)
    error_code: Mapped[str | None] = mapped_column(String(100), default=None)
    ticket_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("tickets.id", ondelete="SET NULL"),
        index=True,
        default=None,
    )
    conversation_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("ticket_conversations.id", ondelete="SET NULL"),
        index=True,
        default=None,
    )
    correlation_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        default=uuid4,
    )
    job_id: Mapped[UUID | None] = mapped_column(Uuid, default=None)
    execution_id: Mapped[UUID | None] = mapped_column(Uuid, default=None)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )
    duration_ms: Mapped[int | None] = mapped_column(Integer, default=None)
    attempt_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )
    idempotency_scope: Mapped[str] = mapped_column(
        String(255),
        default="prompt",
        server_default="prompt",
    )
    idempotency_key: Mapped[str | None] = mapped_column(
        String(255),
        default=None,
    )
    input_tokens: Mapped[int | None] = mapped_column(Integer, default=None)
    output_tokens: Mapped[int | None] = mapped_column(Integer, default=None)
