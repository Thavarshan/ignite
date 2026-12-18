"""Send invitation email job.

This module implements the job that sends an invitation email.
"""

from ignite.app.contracts.mailer import Mailer
from ignite.app.contracts.user_manager import UserManager
from ignite.app.enums.queue import Queue
from ignite.app.jobs.job import Job
from ignite.app.mail.invitation import InvitationMail
from ignite.app.support.repository import Config


class SendInvitationEmailJob(Job):
    """Send the invitation email with a fresh setup link.

    The link is issued when the job runs, so the queue never stores a raw
    setup token. Each run replaces the link sent before it. Users who have
    already set a password are skipped.

    Attributes:
        user_id: Identifier of the invited user.
    """

    queue = Queue.MAIL
    tries = 3
    backoff = (5.0, 30.0, 120.0)

    user_id: int

    async def handle(
        self,
        mailer: Mailer,
        users: UserManager,
        config: Config,
    ) -> None:
        """Issue a setup token for the user and send the invitation.

        Args:
            mailer: Mailer implementation.
            users: User manager that issues setup tokens.
            config: Application configuration.
        """
        user = await users.get(self.user_id)
        if not user.invitation_pending:
            return
        token = await users.issue_setup_token(user.id)
        base = config.require_str("app.web_url").rstrip("/")
        await mailer.send(
            InvitationMail.for_user(
                name=user.name,
                email=user.email,
                link=f"{base}/set-password?token={token}",
            ),
        )
