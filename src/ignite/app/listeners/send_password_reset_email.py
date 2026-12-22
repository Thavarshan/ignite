"""Queue password reset emails.

This listener translates reset-request events into mail jobs.
"""

from ignite.app.contracts.job_dispatcher import JobDispatcher
from ignite.app.contracts.listener import EventListener
from ignite.app.events.event import Event
from ignite.app.events.password_reset_requested import PasswordResetRequested
from ignite.app.jobs.send_password_reset_email import SendPasswordResetEmailJob


class SendPasswordResetEmail(EventListener):
    """Queue reset mail using only the target user's ID.

    Raw reset tokens are generated later inside the worker.
    """

    def __init__(self, jobs: JobDispatcher) -> None:
        """Store the job dispatcher.

        Args:
            jobs: Dispatcher that queues mail work.
        """
        self.jobs = jobs

    async def handle(self, event: Event) -> None:
        """Queue a reset email for a password reset event.

        Args:
            event: Domain event to handle; unrelated events are ignored.
        """
        if not isinstance(event, PasswordResetRequested):
            return
        await self.jobs.dispatch(
            SendPasswordResetEmailJob(user_id=event.user_id),
        )
