"""Test double for RecordingNotifier.

This module implements the RecordingNotifier test double.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.contracts.notifier import Notifier

if TYPE_CHECKING:
    from ignite.app.notifications.notification import Notification


class RecordingNotifier(Notifier):
    """Capture delivered notifications."""

    def __init__(self) -> None:
        """Start with no recorded notifications."""
        self.notifications: list[Notification] = []

    async def notify(self, notification: Notification) -> None:
        """Record ``notification``."""
        self.notifications.append(notification)
