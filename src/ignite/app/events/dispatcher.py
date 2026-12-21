"""Synchronous event dispatcher.

This module implements the synchronous event dispatcher.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from ignite.app.contracts.event_dispatcher import EventDispatcher

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from ignite.app.contracts.listener import EventListener
    from ignite.app.events.event import Event

logger = structlog.get_logger(__name__)


class SyncEventDispatcher(EventDispatcher):
    """Dispatch events to listeners in registration order.

    Attributes:
        listeners: Mapping supplied by the caller.
    """

    def __init__(
        self,
        listeners: Mapping[type[Event], Sequence[EventListener]],
    ) -> None:
        """Store the event-to-listener map.

        Args:
            listeners: Mapping supplied by the caller.
        """
        self._listeners = {
            event: tuple(event_listeners)
            for event, event_listeners in listeners.items()
        }

    def listeners_for(self, event: type[Event]) -> tuple[EventListener, ...]:
        """Return the listeners registered for ``event`` in order.

        Args:
            event: Event type to look up.

        Returns:
            The listeners registered for the event type, in order.
        """
        return self._listeners.get(event, ())

    async def dispatch(self, event: Event) -> None:
        """Send ``event`` to every interested listener.

        Args:
            event: Event being handled.
        """
        for listener in self.listeners_for(type(event)):
            try:
                await listener.handle(event)
            except Exception:
                logger.exception(
                    "listener_failed",
                    listener=type(listener).__name__,
                    event_name=event.event_name,
                )
