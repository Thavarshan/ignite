"""Account deleted email job.

This module implements the account deleted email job.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.jobs.mail_job import MailJob
from ignite.app.mail.account_deleted import AccountDeletedMail

if TYPE_CHECKING:
    from ignite.app.mail.message import MailMessage


class SendAccountDeletedEmailJob(MailJob):
    """Queue the email sent after an account deletion.

    Attributes:
        name: Name of the record.
        email: Email address.
    """

    name: str
    email: str

    def message(self) -> MailMessage:
        """Build the account-deletion message.

        Returns:
            The account-deletion message.
        """
        return AccountDeletedMail.for_user(name=self.name, email=self.email)
