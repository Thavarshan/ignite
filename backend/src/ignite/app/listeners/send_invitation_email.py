"""Send invitation email listener.

This module implements the listener that queues invitation emails.
"""

from ignite.app.contracts.job_dispatcher import JobDispatcher
from ignite.app.contracts.listener import EventListener
from ignite.app.events.event import Event
from ignite.app.events.user_invited import UserInvited
from ignite.app.jobs.send_invitation_email import SendInvitationEmailJob
from ignite.app.support.repository import Config


class SendInvitationEmail(EventListener):
    """Queue an invitation email when an administrator adds a user.

    Attributes:
        jobs: Jobs to dispatch.
        config: Application configuration.
    """

    def __init__(self, jobs: JobDispatcher, config: Config) -> None:
        """Store the job dispatcher and configuration.

        Args:
            jobs: Jobs to dispatch.
            config: Application configuration.
        """
        self.jobs = jobs
        self.config = config

    async def handle(self, event: Event) -> None:
        """Queue the invitation for a user-invited event.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, UserInvited):
            return
        base = self.config.require_str("app.web_url").rstrip("/")
        await self.jobs.dispatch(
            SendInvitationEmailJob(
                name=event.name,
                email=event.email,
                link=f"{base}/set-password?token={event.token}",
            ),
        )
