"""Outbox relay.

This module implements the relay that delivers events left in the outbox.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from ignite.app.events.codec import deserialize

if TYPE_CHECKING:
    from ignite.app.contracts.event_dispatcher import EventDispatcher
    from ignite.app.contracts.outbox_store import OutboxStore
    from ignite.app.support.repository import Config

logger = structlog.get_logger(__name__)


class OutboxRelay:
    """Deliver stored events that no request delivered.

    A request normally delivers its own events right after it commits. The
    relay covers the rest: a process that stopped between the commit and the
    delivery, or an event whose delivery failed. Rows are locked while they
    are delivered, so several relays can run at once.

    Attributes:
        outbox: Store holding the events.
        dispatcher: Dispatcher that delivers an event to its listeners.
        config: Application configuration.
    """

    def __init__(
        self,
        outbox: OutboxStore,
        dispatcher: EventDispatcher,
        config: Config,
    ) -> None:
        """Store the outbox, the delivering dispatcher and configuration.

        Args:
            outbox: Store holding the events.
            dispatcher: Dispatcher that delivers an event to its listeners.
            config: Application configuration.
        """
        self.outbox: OutboxStore = outbox
        self.dispatcher: EventDispatcher = dispatcher
        self.config: Config = config

    async def relay(self) -> int:
        """Deliver due events and remove old delivered ones.

        The caller's transaction commits the delivered marks.

        Returns:
            The number of events delivered.
        """
        due = await self.outbox.due(
            grace=self.config.require_float("events.outbox.grace_seconds"),
            limit=self.config.require_int("events.outbox.batch_size"),
        )
        delivered = 0
        for record in due:
            record.attempts += 1
            try:
                event = deserialize(record.name, record.payload)
                await self.dispatcher.dispatch(event)
            except Exception:
                logger.exception(
                    "outbox_relay_failed",
                    event_id=str(record.id),
                    event_name=record.name,
                )
                continue
            self.outbox.mark_delivered(record)
            delivered += 1
        await self.outbox.prune(
            self.config.require_float("events.outbox.retention_seconds"),
        )
        return delivered
