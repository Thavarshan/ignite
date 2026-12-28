"""Ticket reply mail.

This module implements the ticket reply notification mail.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class TicketReplyMail(MailMessage):
    """Message telling a ticket participant about a new customer-facing reply.

    Queued by the reply notification listener for the mail queue.
    """

    @classmethod
    def for_recipient(
        cls,
        *,
        email: str,
        ticket_id: int,
    ) -> TicketReplyMail:
        """Build a new ticket message notification for the recipient.

        Args:
            email: Email address of the recipient.
            ticket_id: Identifier of the support ticket.

        Returns:
            A notification message for the recipient.
        """
        return cls(
            to=email,
            subject=f"New message on support ticket #{ticket_id}",
            body=f"A new response was posted to support ticket #{ticket_id}.",
        )
