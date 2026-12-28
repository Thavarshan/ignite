"""Ticket assigned email job.

This module implements the ticket assigned email job.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.jobs.mail_job import MailJob
from ignite.app.mail.ticket_assigned import TicketAssignedMail

if TYPE_CHECKING:
    from ignite.app.mail.message import MailMessage


class SendTicketAssignedEmailJob(MailJob):
    """Queue the email telling an agent that a support ticket is theirs.

    Attributes:
        email: Email address of the agent.
        ticket_id: Identifier of the support ticket.
    """

    email: str
    ticket_id: int

    def message(self) -> MailMessage:
        """Build the ticket assignment message.

        Returns:
            The assignment message.
        """
        return TicketAssignedMail.for_agent(
            email=self.email,
            ticket_id=self.ticket_id,
        )
