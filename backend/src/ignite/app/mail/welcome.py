"""Welcome mail.

This module implements the welcome mail.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class WelcomeMail(MailMessage):
    """Welcome message sent after registration.

    Queued by the welcome email listener for the mail queue.
    """

    @classmethod
    def for_user(cls, *, name: str, email: str) -> WelcomeMail:
        """Build a welcome message for ``name`` and ``email``.

        Args:
            name: Name of the record.
            email: Email address.

        Returns:
            A welcome message for ``name`` and ``email``.
        """
        return cls(
            to=email,
            subject="Welcome to Ignite",
            body=f"Hi {name}, welcome to Ignite.",
        )
