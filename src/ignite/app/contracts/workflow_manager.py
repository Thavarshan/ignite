"""Workflow manager contract.

This module implements the workflow manager contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime
    from uuid import UUID

    from ignite.app.models.workflow_run import WorkflowRunRecord
    from ignite.app.pagination.page import Page


@runtime_checkable
class WorkflowManager(Protocol):
    """Read and reserve AI workflow runs for callers outside the worker.

    Implementations of this protocol provide these operations.
    """

    async def find(self, run_id: UUID) -> WorkflowRunRecord | None:
        """Return the run with ``run_id`` or ``None``.

        Args:
            run_id: Identifier of the workflow run.

        Returns:
            The run with ``run_id`` or ``None``.
        """
        ...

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
        ...

    async def reserve(  # noqa: PLR0913
        self,
        *,
        user_id: int,
        prompt: str,
        model: str,
        provider: str | None = None,
        purpose: str = "prompt",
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
        ...

    async def find_by_idempotency_key(
        self,
        user_id: int,
        key: str,
        scope: str,
    ) -> WorkflowRunRecord | None:
        """Return the run that ``user_id`` stored under ``key``, or ``None``.

        Args:
            user_id: Identifier of the user who owns the run.
            key: Idempotency key supplied with the request.
            scope: Operation and resource context for the key.

        Returns:
            The run stored under ``key``, or ``None``.
        """
        ...

    async def for_ticket(self, ticket_id: int) -> Sequence[WorkflowRunRecord]:
        """Return runs associated with a support ticket.

        Args:
            ticket_id: Support ticket identifier.

        Returns:
            Runs associated with the ticket.
        """
        ...

    async def cancel(self, run_id: UUID, *, user_id: int) -> WorkflowRunRecord:
        """Cancel a queued run owned by ``user_id``.

        Args:
            run_id: Workflow run identifier.
            user_id: Owner of the run.

        Returns:
            The run after cancellation.
        """
        ...

    async def prune_expired(self) -> int:
        """Delete workflow records beyond their configured retention age.

        Returns:
            The number of deleted records.
        """
        ...

    async def record_job(self, run_id: UUID, job_id: UUID) -> None:
        """Associate the queue job identifier with a run.

        Args:
            run_id: Workflow run identifier.
            job_id: Queue job identifier.
        """
        ...

    async def tokens_since(self, user_id: int, since: datetime) -> int:
        """Return the tokens ``user_id``'s runs used since ``since``.

        Args:
            user_id: Identifier of the user who owns the runs.
            since: Only runs created at or after this moment are counted.

        Returns:
            The input and output tokens recorded on those runs.
        """
        ...
