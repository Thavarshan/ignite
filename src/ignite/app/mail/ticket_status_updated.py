"""Ticket status update mail.

This module implements the ticket status update mail message.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class TicketStatusUpdatedMail(MailMessage):
    """Message notifying a requester that a ticket status changed.

    This mail is sent after a staff member updates the ticket status.
    """

    @classmethod
    def for_requester(
        cls,
        *,
        email: str,
        ticket_id: int,
        status: str,
    ) -> TicketStatusUpdatedMail:
        """Build a status update message for the ticket requester.

        Args:
            email: Email address of the requester.
            ticket_id: Identifier of the support ticket.
            status: New status of the support ticket.

        Returns:
            A status update message for the requester.
        """
        return cls(
            to=email,
            subject=f"Support ticket #{ticket_id} status updated",
            body=(
                f"The status of support ticket #{ticket_id} changed to "
                f"{status}."
            ),
        )
