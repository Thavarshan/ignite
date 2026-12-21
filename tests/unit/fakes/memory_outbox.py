"""Test double for MemoryOutbox.

This module implements the MemoryOutbox test double.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from ignite.app.contracts.outbox_store import OutboxStore
from ignite.app.events.codec import serialize
from ignite.app.models.outbox_event import OutboxEventRecord

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.events.event import Event


class MemoryOutbox(OutboxStore):
    """Outbox keeping staged events in a list."""

    def __init__(self) -> None:
        """Start with no stored events."""
        self.records: list[OutboxEventRecord] = []

    def stage(self, event: Event) -> OutboxEventRecord:
        """Keep a record of ``event``."""
        record = OutboxEventRecord(
            name=type(event).__name__,
            payload=serialize(event),
            attempts=0,
        )
        self.records.append(record)
        return record

    def mark_delivered(self, record: OutboxEventRecord) -> None:
        """Mark ``record`` delivered now."""
        record.delivered_at = datetime.now(UTC)

    async def due(
        self,
        *,
        grace: float,
        limit: int,
    ) -> Sequence[OutboxEventRecord]:
        """Return the undelivered records."""
        return [r for r in self.records if r.delivered_at is None][:limit]

    async def prune(self, retention: float) -> int:
        """Remove nothing."""
        return 0
