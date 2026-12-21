"""Role changed email job.

This module implements the role changed email job.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.jobs.mail_job import MailJob
from ignite.app.mail.role_changed import RoleChangedMail

if TYPE_CHECKING:
    from ignite.app.mail.message import MailMessage


class SendRoleChangedEmailJob(MailJob):
    """Queue the email telling a user that an elevated role changed.

    Attributes:
        email: Email address of the user.
        role_name: Name of the role that changed.
        assigned: Whether the role was granted rather than removed.
    """

    email: str
    role_name: str
    assigned: bool

    def message(self) -> MailMessage:
        """Build the role change message.

        Returns:
            The role change message.
        """
        return RoleChangedMail.for_user(
            email=self.email,
            role_name=self.role_name,
            assigned=self.assigned,
        )
