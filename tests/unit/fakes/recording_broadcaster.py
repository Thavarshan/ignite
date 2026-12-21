"""Test double for RecordingBroadcaster.

This module implements the RecordingBroadcaster test double.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.contracts.broadcaster import Broadcaster

if TYPE_CHECKING:
    from ignite.app.events.event import Event


class RecordingBroadcaster(Broadcaster):
    """Capture broadcast events."""

    def __init__(self) -> None:
        """Start with no recorded broadcasts."""
        self.broadcasts: list[tuple[str, Event]] = []

    async def broadcast(self, channel: str, event: Event) -> None:
        """Record ``event`` on ``channel``."""
        self.broadcasts.append((channel, event))
