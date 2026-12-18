"""Outbox store contract.

This module implements the outbox store contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.events.event import Event
    from ignite.app.models.outbox_event import OutboxEventRecord


@runtime_checkable
class OutboxStore(Protocol):
    """Store domain events in the transaction that raised them.

    Implementations of this protocol provide these operations.
    """

    def stage(self, event: Event) -> OutboxEventRecord:
        """Stage ``event`` for storage with the current transaction.

        Args:
            event: Event being stored.

        Returns:
            The staged record.
        """
        ...

    def mark_delivered(self, record: OutboxEventRecord) -> None:
        """Record that the listeners of ``record`` have run.

        Args:
            record: Stored event that was delivered.
        """
        ...

    async def due(
        self,
        *,
        grace: float,
        limit: int,
    ) -> Sequence[OutboxEventRecord]:
        """Lock and return events that were stored but never delivered.

        Args:
            grace: Only events stored at least this many seconds ago are
                returned, so the request that stored one can deliver it.
            limit: Maximum number of events to return.

        Returns:
            The undelivered events, oldest first.
        """
        ...

    async def prune(self, retention: float) -> int:
        """Delete delivered events older than ``retention`` seconds.

        Args:
            retention: Age in seconds after which delivered events go.

        Returns:
            The number of events removed.
        """
        ...
