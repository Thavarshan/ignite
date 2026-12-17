"""Account deleted mail.

This module implements the account deleted mail.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class AccountDeletedMail(MailMessage):
    """Message sent after an account deletion.

    Message confirming that an account was deleted.

    Sent to the address of the deleted account after the deletion completes.
    """

    @classmethod
    def for_user(cls, *, name: str, email: str) -> AccountDeletedMail:
        """Build an account-deletion message.

        Args:
            name: Name of the record.
            email: Email address.

        Returns:
            An account-deletion message.
        """
        return cls(
            to=email,
            subject="Your Ignite account was deleted",
            body=f"Hi {name}, your account has been deleted.",
        )
