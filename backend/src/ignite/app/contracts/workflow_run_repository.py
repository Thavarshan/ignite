"""Workflow run repository contract.

This module implements the workflow run repository contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from uuid import UUID

    from ignite.app.models.workflow_run import WorkflowRunRecord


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
    ) -> WorkflowRunRecord | None:
        """Return the run that ``user_id`` stored under ``key``, or ``None``.

        Args:
            user_id: Identifier of the user who owns the run.
            key: Idempotency key supplied with the request.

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
