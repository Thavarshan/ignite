"""Ticket assigned mail.

This module implements the ticket assigned mail message.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class TicketAssignedMail(MailMessage):
    """Message telling an agent that a support ticket was assigned to them.

    Queued by the assigned agent notification listener for the mail queue.
    """

    @classmethod
    def for_agent(
        cls,
        *,
        email: str,
        ticket_id: int,
    ) -> TicketAssignedMail:
        """Build an assignment message for an agent.

        Args:
            email: Email address of the agent.
            ticket_id: Identifier of the support ticket.

        Returns:
            An assignment message for the agent.
        """
        return cls(
            to=email,
            subject=f"Support ticket #{ticket_id} assigned",
            body=f"You were assigned support ticket #{ticket_id}.",
        )
