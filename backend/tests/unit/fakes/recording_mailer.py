"""Test double for RecordingMailer.

This module implements the RecordingMailer test double.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.contracts.mailer import Mailer

if TYPE_CHECKING:
    from ignite.app.mail.message import MailMessage


class RecordingMailer(Mailer):
    """Capture sent mail messages."""

    def __init__(self) -> None:
        """Start with no recorded messages."""
        self.messages: list[MailMessage] = []

    async def send(self, message: MailMessage) -> None:
        """Record ``message``."""
        self.messages.append(message)
