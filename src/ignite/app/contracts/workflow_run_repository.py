"""Workflow run repository contract.

This module implements the workflow run repository contract.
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
class WorkflowRunRepository(Protocol):
    """Persistence operations for workflow runs.

    Implementations of this protocol provide these operations.
    """

    async def find(self, identifier: UUID) -> WorkflowRunRecord | None:
        """Return the run with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.

        Returns:
            The run with ``identifier`` or ``None``.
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

    async def add(self, instance: WorkflowRunRecord) -> WorkflowRunRecord:
        """Persist and return ``instance``.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance``.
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

    async def add_or_find(
        self,
        instance: WorkflowRunRecord,
    ) -> tuple[WorkflowRunRecord, bool]:
        """Persist ``instance``, or return the run already stored under its key.

        Args:
            instance: Model instance to persist.

        Returns:
            The persisted run, and whether this call created it.
        """
        ...

    async def save(self, instance: WorkflowRunRecord) -> WorkflowRunRecord:
        """Flush changes to ``instance`` and return it.

        Args:
            instance: Model instance to persist.

        Returns:
            Changes to ``instance`` and return it.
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

    async def for_ticket(self, ticket_id: int) -> Sequence[WorkflowRunRecord]:
        """Return runs associated with a ticket, newest first.

        Args:
            ticket_id: Support ticket identifier.

        Returns:
            Runs associated with the ticket.
        """
        ...

    async def claim(
        self,
        run_id: UUID,
        *,
        execution_id: UUID,
        started_at: datetime,
    ) -> WorkflowRunRecord | None:
        """Atomically claim a queued or failed run for execution.

        Args:
            run_id: Workflow run identifier.
            execution_id: Identifier assigned to this graph attempt.
            started_at: Time the attempt starts.

        Returns:
            The claimed run, or ``None`` if its state changed.
        """
        ...

    async def cancel_queued(
        self,
        run_id: UUID,
        *,
        user_id: int,
        cancelled_at: datetime,
    ) -> WorkflowRunRecord | None:
        """Atomically cancel a queued run owned by ``user_id``.

        Args:
            run_id: Workflow run identifier.
            user_id: Owner of the run.
            cancelled_at: Time the run was cancelled.

        Returns:
            The cancelled run, or ``None`` if it was not queued.
        """
        ...

    async def prune_older_than(self, retention_days: int) -> int:
        """Delete workflow records older than the configured retention period.

        Args:
            retention_days: Age in whole days after which records are removed.

        Returns:
            The number of deleted records.
        """
        ...
