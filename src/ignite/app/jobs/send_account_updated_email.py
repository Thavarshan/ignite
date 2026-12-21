"""Account updated email job.

This module implements the account updated email job.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.jobs.mail_job import MailJob
from ignite.app.mail.account_updated import AccountUpdatedMail

if TYPE_CHECKING:
    from ignite.app.mail.message import MailMessage


class SendAccountUpdatedEmailJob(MailJob):
    """Queue the email sent after an account update.

    Attributes:
        name: Name of the record.
        email: Email address.
    """

    name: str
    email: str

    def message(self) -> MailMessage:
        """Build the account-update message.

        Returns:
            The account-update message.
        """
        return AccountUpdatedMail.for_user(name=self.name, email=self.email)
