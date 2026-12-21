"""Reply posted mail.

This module implements the reply posted mail.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class ReplyPostedMail(MailMessage):
    """Message telling a thread author about a new reply.

    Queued by the reply notification listener for the mail queue.
    """

    @classmethod
    def for_author(
        cls,
        *,
        email: str,
        thread_title: str,
        thread_id: int,
    ) -> ReplyPostedMail:
        """Build a reply message for the author of a thread.

        Args:
            email: Email address of the thread author.
            thread_title: Title of the thread that received the reply.
            thread_id: Identifier of the thread.

        Returns:
            A reply message for the thread author.
        """
        return cls(
            to=email,
            subject=f"New reply on {thread_title}",
            body=f"Someone replied to your thread {thread_id}: {thread_title}.",
        )
