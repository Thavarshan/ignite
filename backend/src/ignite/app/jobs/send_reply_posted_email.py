"""Reply posted email job.

This module implements the reply posted email job.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.jobs.mail_job import MailJob
from ignite.app.mail.reply_posted import ReplyPostedMail

if TYPE_CHECKING:
    from ignite.app.mail.message import MailMessage


class SendReplyPostedEmailJob(MailJob):
    """Queue the email telling a thread author about a new reply.

    Attributes:
        email: Email address of the thread author.
        thread_title: Title of the thread that received the reply.
        thread_id: Identifier of the thread.
    """

    email: str
    thread_title: str
    thread_id: int

    def message(self) -> MailMessage:
        """Build the reply message.

        Returns:
            The reply message.
        """
        return ReplyPostedMail.for_author(
            email=self.email,
            thread_title=self.thread_title,
            thread_id=self.thread_id,
        )
