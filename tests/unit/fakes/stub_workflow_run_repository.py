"""Test double for StubWorkflowRunRepository.

This module implements the StubWorkflowRunRepository test double.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime
    from uuid import UUID

    from ignite.app.models.workflow_run import WorkflowRunRecord
    from ignite.app.pagination.page import Page


class StubWorkflowRunRepository(WorkflowRunRepository):
    """Workflow run repository stub recording added records."""

    def __init__(self, record: WorkflowRunRecord | None = None) -> None:
        """Store the record ``find`` should return."""
        self.record = record
        self.records: list[WorkflowRunRecord] = []

    async def find(self, identifier: UUID) -> WorkflowRunRecord | None:
        """Return the preset record."""
        return self.record

    async def add(self, instance: WorkflowRunRecord) -> WorkflowRunRecord:
        """Record and return ``instance``."""
        self.records.append(instance)
        return instance

    async def save(self, instance: WorkflowRunRecord) -> WorkflowRunRecord:
        """Return ``instance`` unchanged."""
        return instance

    async def for_user(
        self,
        user_id: int,
        page: Page | None = None,
    ) -> Sequence[WorkflowRunRecord]:
        """Return the recorded runs of ``user_id``, newest first."""
        runs = [record for record in self.records if record.user_id == user_id]
        runs.reverse()
        if page is None:
            return runs
        return runs[page.offset : page.offset + page.limit]

    async def find_by_idempotency_key(
        self,
        user_id: int,
        key: str,
    ) -> WorkflowRunRecord | None:
        """Return the recorded run stored under ``key`` for ``user_id``."""
        return next(
            (
                record
                for record in self.records
                if record.user_id == user_id and record.idempotency_key == key
            ),
            None,
        )

    async def add_or_find(
        self,
        instance: WorkflowRunRecord,
    ) -> tuple[WorkflowRunRecord, bool]:
        """Record ``instance`` unless its idempotency key was already used."""
        if instance.idempotency_key is not None:
            existing = await self.find_by_idempotency_key(
                instance.user_id,
                instance.idempotency_key,
            )
            if existing is not None:
                return existing, False
        return await self.add(instance), True

    async def tokens_since(self, user_id: int, since: datetime) -> int:
        """Return the tokens recorded on the runs of ``user_id``."""
        return sum(
            (record.input_tokens or 0) + (record.output_tokens or 0)
            for record in self.records
            if record.user_id == user_id
        )

    async def prune_older_than(self, retention_days: int) -> int:
        """No-op retention pruning for this in-memory test double."""
        return 0
