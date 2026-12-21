"""Account deleted email listener.

This module implements the account deleted email listener.
"""

from ignite.app.contracts.job_dispatcher import (
    JobDispatcher,
)
from ignite.app.contracts.listener import EventListener
from ignite.app.events.event import Event
from ignite.app.events.user_deleted import UserDeleted
from ignite.app.jobs.send_account_deleted_email import (
    SendAccountDeletedEmailJob,
)


class SendAccountDeletedEmail(EventListener):
    """Queue an email when a user is deleted.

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
        """Queue the account-deletion message.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, UserDeleted):
            return
        await self.jobs.dispatch(
            SendAccountDeletedEmailJob(
                name=event.name,
                email=event.email,
            ),
        )
