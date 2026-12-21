"""SQLAlchemy outbox repository.

This module implements the sQLAlchemy outbox repository.
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select

from ignite.app.contracts.outbox_store import OutboxStore
from ignite.app.events.codec import serialize
from ignite.app.events.event import Event
from ignite.app.models.outbox_event import OutboxEventRecord
from ignite.app.repositories.repository import Repository


class SqlOutboxRepository(Repository[OutboxEventRecord], OutboxStore):
    """Persist domain events with the request's transaction.

    Events are written on the request-scoped session, so they commit or roll
    back together with the change that raised them.
    """

    model = OutboxEventRecord

    def stage(self, event: Event) -> OutboxEventRecord:
        """Stage ``event`` for storage with the current transaction.

        Args:
            event: Event being stored.

        Returns:
            The staged record.
        """
        record = OutboxEventRecord(
            name=type(event).__name__,
            payload=serialize(event),
        )
        self.session.add(record)
        return record

    def mark_delivered(self, record: OutboxEventRecord) -> None:
        """Record that the listeners of ``record`` have run.

        Args:
            record: Stored event that was delivered.
        """
        record.delivered_at = datetime.now(UTC)

    async def due(
        self,
        *,
        grace: float,
        limit: int,
    ) -> Sequence[OutboxEventRecord]:
        """Lock and return events that were stored but never delivered.

        Rows locked by another relay are skipped, so several workers can
        relay at once without delivering an event twice.

        Args:
            grace: Only events stored at least this many seconds ago are
                returned, so the request that stored one can deliver it.
            limit: Maximum number of events to return.

        Returns:
            The undelivered events, oldest first.
        """
        cutoff = datetime.now(UTC) - timedelta(seconds=grace)
        result = await self.session.scalars(
            select(OutboxEventRecord)
            .where(
                OutboxEventRecord.delivered_at.is_(None),
                OutboxEventRecord.created_at <= cutoff,
            )
            .order_by(OutboxEventRecord.created_at)
            .limit(limit)
            .with_for_update(skip_locked=True),
        )
        return list(result.all())

    async def prune(self, retention: float) -> int:
        """Delete delivered events older than ``retention`` seconds.

        Args:
            retention: Age in seconds after which delivered events go.

        Returns:
            The number of events removed.
        """
        cutoff = datetime.now(UTC) - timedelta(seconds=retention)
        result = await self.session.execute(
            delete(OutboxEventRecord).where(
                OutboxEventRecord.delivered_at <= cutoff,
            ),
        )
        return int(getattr(result, "rowcount", 0) or 0)
