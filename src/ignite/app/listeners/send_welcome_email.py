"""Welcome email listener.

This module implements the welcome email listener.
"""

from ignite.app.contracts.job_dispatcher import (
    JobDispatcher,
)
from ignite.app.contracts.listener import EventListener
from ignite.app.events.event import Event
from ignite.app.events.user_registered import UserRegistered
from ignite.app.jobs.send_welcome_email import SendWelcomeEmailJob


class SendWelcomeEmail(EventListener):
    """Queue a welcome email when a user registers.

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
        """Queue the welcome message for a registration event.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, UserRegistered):
            return
        await self.jobs.dispatch(
            SendWelcomeEmailJob(name=event.name, email=event.email),
        )
