"""Invitation mail.

This module implements the invitation mail.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class InvitationMail(MailMessage):
    """Invitation to set a password for a new account.

    Queued by the invitation email listener for the mail queue.
    """

    @classmethod
    def for_user(cls, *, name: str, email: str, link: str) -> InvitationMail:
        """Build an invitation for ``name`` and ``email`` with ``link``.

        Args:
            name: Name of the record.
            email: Email address.
            link: Link that lets the user set their password.

        Returns:
            An invitation message for ``name`` and ``email``.
        """
        return cls(
            to=email,
            subject="You have been invited to Ignite",
            body=(
                f"Hi {name}, an administrator has created an Ignite account "
                f"for you. Set your password with this link, which can be "
                f"used once and expires in 72 hours:\n\n{link}"
            ),
        )
