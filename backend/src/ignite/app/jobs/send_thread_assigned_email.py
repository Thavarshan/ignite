"""Thread assigned email job.

This module implements the thread assigned email job.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.jobs.mail_job import MailJob
from ignite.app.mail.thread_assigned import ThreadAssignedMail

if TYPE_CHECKING:
    from ignite.app.mail.message import MailMessage


class SendThreadAssignedEmailJob(MailJob):
    """Queue the email telling an agent that a support thread is theirs.

    Attributes:
        email: Email address of the agent.
        thread_title: Title of the support thread.
        thread_id: Identifier of the support thread.
    """

    email: str
    thread_title: str
    thread_id: int

    def message(self) -> MailMessage:
        """Build the assignment message.

        Returns:
            The assignment message.
        """
        return ThreadAssignedMail.for_agent(
            email=self.email,
            thread_title=self.thread_title,
            thread_id=self.thread_id,
        )
