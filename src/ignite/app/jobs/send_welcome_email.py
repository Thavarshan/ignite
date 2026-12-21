"""Welcome email job.

This module implements the welcome email job.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.jobs.mail_job import MailJob
from ignite.app.mail.welcome import WelcomeMail

if TYPE_CHECKING:
    from ignite.app.mail.message import MailMessage


class SendWelcomeEmailJob(MailJob):
    """Queue the welcome email sent after registration.

    Attributes:
        name: Name of the record.
        email: Email address.
    """

    name: str
    email: str

    def message(self) -> MailMessage:
        """Build the welcome message.

        Returns:
            The welcome message.
        """
        return WelcomeMail.for_user(name=self.name, email=self.email)
