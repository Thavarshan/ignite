"""Ticket status update email job.

This module implements the email job for ticket status updates.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.jobs.mail_job import MailJob
from ignite.app.mail.ticket_status_updated import TicketStatusUpdatedMail

if TYPE_CHECKING:
    from ignite.app.mail.message import MailMessage


class SendTicketStatusUpdatedEmailJob(MailJob):
    """Queue an email informing a requester about a ticket status change.

    Attributes:
        email: Email address of the requester.
        ticket_id: Identifier of the support ticket.
        status: New status of the support ticket.
    """

    email: str
    ticket_id: int
    status: str

    def message(self) -> MailMessage:
        """Build the ticket status update email.

        Returns:
            The status update message.
        """
        return TicketStatusUpdatedMail.for_requester(
            email=self.email,
            ticket_id=self.ticket_id,
            status=self.status,
        )
