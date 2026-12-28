"""Assigned agent notification listener.

This module implements the listener that tells an agent when a support
thread is assigned to them.
"""

from ignite.app.contracts.job_dispatcher import (
    JobDispatcher,
)
from ignite.app.contracts.listener import EventListener
from ignite.app.contracts.notifier import (
    Notifier,
)
from ignite.app.contracts.user_repository import (
    UserRepository,
)
from ignite.app.events.event import Event
from ignite.app.events.thread_created import ThreadCreated
from ignite.app.events.ticket_assigned import TicketAssigned
from ignite.app.jobs.send_thread_assigned_email import (
    SendThreadAssignedEmailJob,
)
from ignite.app.jobs.send_ticket_assigned_email import (
    SendTicketAssignedEmailJob,
)
from ignite.app.notifications.notification import Notification


class NotifyAssignedAgent(EventListener):
    """Notify the agent a new support thread was assigned to.

    Attributes:
        jobs: Jobs to dispatch.
        notifier: Notifier delivering in-app notifications.
        users: User repository.
    """

    def __init__(
        self,
        jobs: JobDispatcher,
        notifier: Notifier,
        users: UserRepository,
    ) -> None:
        """Store the job dispatcher, notifier and user repository.

        Args:
            jobs: Jobs to dispatch.
            notifier: Notifier delivering in-app notifications.
            users: User repository.
        """
        self.jobs = jobs
        self.notifier = notifier
        self.users = users

    async def handle(self, event: Event) -> None:
        """Notify the agent when a thread or ticket is assigned to them.

        Args:
            event: Event being handled.
        """
        if isinstance(event, TicketAssigned):
            if (
                event.assigned_to_id is None
                or event.assigned_to_id == event.actor_user_id
            ):
                return
            agent = await self.users.find(event.assigned_to_id)
            if agent is None:
                return
            await self.notifier.notify(
                Notification(
                    recipient=agent.email,
                    message=(
                        f"Support ticket #{event.ticket_id} is assigned to you."
                    ),
                ),
            )
            await self.jobs.dispatch(
                SendTicketAssignedEmailJob(
                    email=agent.email,
                    ticket_id=event.ticket_id,
                ),
            )
            return
        if not isinstance(event, ThreadCreated):
            return
        if (
            event.assigned_to_id is None
            or event.assigned_to_id == event.user_id
        ):
            return
        agent = await self.users.find(event.assigned_to_id)
        if agent is None:
            return
        await self.notifier.notify(
            Notification(
                recipient=agent.email,
                message=f"Support thread {event.thread_id} is assigned to you.",
            ),
        )
        await self.jobs.dispatch(
            SendThreadAssignedEmailJob(
                email=agent.email,
                thread_title=event.title,
                thread_id=event.thread_id,
            ),
        )
