"""Send invitation email listener.

This module implements the listener that queues invitation emails.
"""

from ignite.app.contracts.job_dispatcher import JobDispatcher
from ignite.app.contracts.listener import EventListener
from ignite.app.events.event import Event
from ignite.app.events.user_invited import UserInvited
from ignite.app.jobs.send_invitation_email import SendInvitationEmailJob


class SendInvitationEmail(EventListener):
    """Queue an invitation email when an administrator adds a user.

    Attributes:
        jobs: Jobs to dispatch.
    """

    def __init__(self, jobs: JobDispatcher) -> None:
        """Store the job dispatcher.

        Args:
            jobs: Jobs to dispatch.
        """
        self.jobs = jobs

    async def handle(self, event: Event) -> None:
        """Queue the invitation for a user-invited event.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, UserInvited):
            return
        await self.jobs.dispatch(SendInvitationEmailJob(user_id=event.user_id))
