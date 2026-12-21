"""Thread assigned mail.

This module implements the thread assigned mail.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class ThreadAssignedMail(MailMessage):
    """Message telling an agent that a support thread was assigned to them.

    Queued by the assigned agent notification listener for the mail queue.
    """

    @classmethod
    def for_agent(
        cls,
        *,
        email: str,
        thread_title: str,
        thread_id: int,
    ) -> ThreadAssignedMail:
        """Build an assignment message for an agent.

        Args:
            email: Email address of the agent.
            thread_title: Title of the support thread.
            thread_id: Identifier of the support thread.

        Returns:
            An assignment message for the agent.
        """
        return cls(
            to=email,
            subject=f"Support thread assigned: {thread_title}",
            body=(
                f"You were assigned support thread {thread_id}: {thread_title}."
            ),
        )
