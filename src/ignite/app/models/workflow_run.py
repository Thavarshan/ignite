"""Workflow run model.

This module implements the workflow run model.
"""

from uuid import UUID, uuid4

from sqlalchemy import (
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
    """

    __tablename__ = "workflow_runs"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_workflow_runs_user_id_idempotency_key",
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
    prompt: Mapped[str] = mapped_column(Text)
    response: Mapped[str | None] = mapped_column(Text, default=None)
    error: Mapped[str | None] = mapped_column(Text, default=None)
    idempotency_key: Mapped[str | None] = mapped_column(
        String(255),
        default=None,
    )
    input_tokens: Mapped[int | None] = mapped_column(Integer, default=None)
    output_tokens: Mapped[int | None] = mapped_column(Integer, default=None)
