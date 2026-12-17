"""Deferred event dispatcher.

This module implements the event dispatcher that holds events until the
request's transaction has committed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.contracts.event_dispatcher import EventDispatcher

if TYPE_CHECKING:
    from ignite.app.events.event import Event


class DeferredEventDispatcher(EventDispatcher):
    """Hold events until ``flush`` delivers them after a commit.

    Events held for a request that fails are never delivered, because the
    request's container is discarded without flushing.

    Attributes:
        dispatcher: Dispatcher that delivers the held events.
    """

    def __init__(self, dispatcher: EventDispatcher) -> None:
        """Store the dispatcher that delivers held events.

        Args:
            dispatcher: Dispatcher that delivers the held events.
        """
        self.dispatcher: EventDispatcher = dispatcher
        self._pending: list[Event] = []

    async def dispatch(self, event: Event) -> None:
        """Hold ``event`` until the next flush.

        Args:
            event: Event being handled.
        """
        self._pending.append(event)

    async def flush(self) -> None:
        """Deliver every held event in the order it was dispatched.

        The held events are cleared before delivery, so a flush never
        delivers the same event twice.
        """
        pending, self._pending = self._pending, []
        for event in pending:
            await self.dispatcher.dispatch(event)
