"""Send invitation email job.

This module implements the job that sends an invitation email.
"""

from ignite.app.jobs.mail_job import MailJob
from ignite.app.mail.invitation import InvitationMail
from ignite.app.mail.message import MailMessage


class SendInvitationEmailJob(MailJob):
    """Queue the invitation email sent when an administrator adds a user.

    Attributes:
        name: Name of the record.
        email: Email address.
        link: Link that lets the user set their password.
    """

    name: str
    email: str
    link: str

    def message(self) -> MailMessage:
        """Build the invitation message.

        Returns:
            The invitation message.
        """
        return InvitationMail.for_user(
            name=self.name,
            email=self.email,
            link=self.link,
        )
