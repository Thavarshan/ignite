"""Ticket requester notification listener.

This module notifies ticket requesters when staff change a ticket's status.
"""

from ignite.app.contracts.job_dispatcher import JobDispatcher
from ignite.app.contracts.listener import EventListener
from ignite.app.contracts.notifier import Notifier
from ignite.app.contracts.user_repository import UserRepository
from ignite.app.events.event import Event
from ignite.app.events.ticket_updated import TicketUpdated
from ignite.app.jobs.send_ticket_status_updated_email import (
    SendTicketStatusUpdatedEmailJob,
)
from ignite.app.notifications.notification import Notification


class NotifyTicketRequester(EventListener):
    """Notify a requester when their ticket status changes.

    Attributes:
        jobs: Jobs to dispatch.
        notifier: Notifier delivering user notifications.
        users: User repository.
    """

    def __init__(
        self,
        jobs: JobDispatcher,
        notifier: Notifier,
        users: UserRepository,
    ) -> None:
        """Store the job dispatcher, notifier, and user repository.

        Args:
            jobs: Jobs to dispatch.
            notifier: Notifier delivering user notifications.
            users: User repository.
        """
        self.jobs = jobs
        self.notifier = notifier
        self.users = users

    async def handle(self, event: Event) -> None:
        """Notify the requester only for a status change made by someone else.

        Args:
            event: Event being handled.
        """
        if (
            not isinstance(event, TicketUpdated)
            or event.status is None
            or event.actor_user_id == event.user_id
        ):
            return
        requester = await self.users.find(event.user_id)
        if requester is None:
            return
        await self.notifier.notify(
            Notification(
                recipient=requester.email,
                message=(
                    f"Support ticket #{event.ticket_id} status changed "
                    f"to {event.status}."
                ),
            ),
        )
        await self.jobs.dispatch(
            SendTicketStatusUpdatedEmailJob(
                email=requester.email,
                ticket_id=event.ticket_id,
                status=event.status,
            ),
        )
