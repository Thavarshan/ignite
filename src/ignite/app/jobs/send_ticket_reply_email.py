"""Ticket reply email job.

This module implements the ticket reply email job.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.jobs.mail_job import MailJob
from ignite.app.mail.ticket_reply import TicketReplyMail

if TYPE_CHECKING:
    from ignite.app.mail.message import MailMessage


class SendTicketReplyEmailJob(MailJob):
    """Queue the email telling a ticket participant about a new reply.

    Attributes:
        email: Email address of the participant.
        ticket_id: Identifier of the support ticket.
    """

    email: str
    ticket_id: int

    def message(self) -> MailMessage:
        """Build the ticket reply message.

        Returns:
            The reply message.
        """
        return TicketReplyMail.for_recipient(
            email=self.email,
            ticket_id=self.ticket_id,
        )
