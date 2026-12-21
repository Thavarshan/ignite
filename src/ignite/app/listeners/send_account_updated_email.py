"""Account updated email listener.

This module implements the account updated email listener.
"""

from ignite.app.contracts.job_dispatcher import (
    JobDispatcher,
)
from ignite.app.contracts.listener import EventListener
from ignite.app.events.event import Event
from ignite.app.events.user_updated import UserUpdated
from ignite.app.jobs.send_account_updated_email import (
    SendAccountUpdatedEmailJob,
)


class SendAccountUpdatedEmail(EventListener):
    """Queue an email when a user profile changes.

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
        """Queue the account-update message.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, UserUpdated):
            return
        await self.jobs.dispatch(
            SendAccountUpdatedEmailJob(
                name=event.name,
                email=event.email,
            ),
        )
