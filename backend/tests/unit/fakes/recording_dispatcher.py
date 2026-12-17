"""Test double for RecordingDispatcher.

This module implements the RecordingDispatcher test double.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.contracts.event_dispatcher import EventDispatcher

if TYPE_CHECKING:
    from ignite.app.events.event import Event


class RecordingDispatcher(EventDispatcher):
    """Capture dispatched domain events."""

    def __init__(self) -> None:
        """Start with no recorded events."""
        self.events: list[Event] = []

    async def dispatch(self, event: Event) -> None:
        """Record ``event``."""
        self.events.append(event)
