"""Lifecycle event broadcaster base listener.

This module implements the base listener that broadcasts a fixed set
of domain events to one channel.
"""

from typing import ClassVar

from ignite.app.contracts.broadcaster import (
    Broadcaster,
)
from ignite.app.contracts.listener import EventListener
from ignite.app.events.event import Event


class BroadcastLifecycleEvent(EventListener):
    """Broadcast the configured lifecycle events to one channel.

    Subclasses declare the ``channel`` and the ``events`` they relay.

    Attributes:
        broadcaster: Event broadcaster.
        channel: Name of the channel the events are broadcast to.
        events: Event types relayed to the channel.
    """

    channel: ClassVar[str] = ""
    events: ClassVar[tuple[type[Event], ...]] = ()

    def __init__(self, broadcaster: Broadcaster) -> None:
        """Store the broadcaster.

        Args:
            broadcaster: Event broadcaster.
        """
        self.broadcaster = broadcaster

    async def handle(self, event: Event) -> None:
        """Broadcast the event when it is one of the configured events.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, self.events):
            return
        await self.broadcaster.broadcast(self.channel, event)
