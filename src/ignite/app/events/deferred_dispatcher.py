"""Deferred event dispatcher.

This module implements the dispatcher that stores events with the
transaction and delivers them after it commits.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from ignite.app.contracts.event_dispatcher import EventDispatcher

if TYPE_CHECKING:
    from ignite.app.contracts.outbox_store import OutboxStore
    from ignite.app.events.event import Event
    from ignite.app.models.outbox_event import OutboxEventRecord

logger = structlog.get_logger(__name__)


class DeferredEventDispatcher(EventDispatcher):
    """Store events with the transaction and deliver them after the commit.

    Each event is written to the outbox on the request's session, so it
    commits or rolls back together with the change that raised it. ``flush``
    then delivers the stored events and marks them delivered. An event whose
    delivery never completes, for example because the process stopped between
    the commit and the delivery, stays in the outbox and is delivered later by
    the relay. Delivery is therefore at least once.

    Events held for a request that fails are discarded with its transaction.

    Attributes:
        dispatcher: Dispatcher that delivers the stored events.
        outbox: Store the events are written to.
    """

    def __init__(
        self,
        dispatcher: EventDispatcher,
        outbox: OutboxStore,
    ) -> None:
        """Store the delivering dispatcher and the outbox.

        Args:
            dispatcher: Dispatcher that delivers the stored events.
            outbox: Store the events are written to.
        """
        self.dispatcher: EventDispatcher = dispatcher
        self.outbox: OutboxStore = outbox
        self._pending: list[tuple[Event, OutboxEventRecord]] = []

    async def dispatch(self, event: Event) -> None:
        """Store ``event`` in the current transaction until the next flush.

        Args:
            event: Event being handled.
        """
        self._pending.append((event, self.outbox.stage(event)))

    def discard(self) -> None:
        """Forget the held events.

        Called when the transaction was rolled back, so nothing is delivered.
        """
        self._pending.clear()

    async def flush(self) -> None:
        """Deliver every stored event in the order it was dispatched.

        The held events are cleared before delivery, so a flush never
        delivers the same event twice. An event that fails to deliver is left
        undelivered for the relay and the rest are still delivered. The
        delivered marks are written by the caller's next commit.
        """
        pending, self._pending = self._pending, []
        for event, record in pending:
            try:
                await self.dispatcher.dispatch(event)
            except Exception:
                logger.exception(
                    "event_delivery_failed",
                    event_name=event.event_name,
                )
                continue
            self.outbox.mark_delivered(record)
