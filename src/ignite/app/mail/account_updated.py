"""Account updated mail.

This module implements the account updated mail.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class AccountUpdatedMail(MailMessage):
    """Message sent after an account update.

    Message confirming that account details changed.

    Sent to the account address after an update is saved.
    """

    @classmethod
    def for_user(cls, *, name: str, email: str) -> AccountUpdatedMail:
        """Build an account-update message.

        Args:
            name: Name of the record.
            email: Email address.

        Returns:
            An account-update message.
        """
        return cls(
            to=email,
            subject="Your Ignite account was updated",
            body=f"Hi {name}, your account details were updated.",
        )
