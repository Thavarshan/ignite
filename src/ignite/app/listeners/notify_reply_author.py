"""Reply author notification listener.

This module implements the listener that tells a thread's author about
replies posted by other users.
"""

from ignite.app.contracts.job_dispatcher import (
    JobDispatcher,
)
from ignite.app.contracts.listener import EventListener
from ignite.app.contracts.notifier import (
    Notifier,
)
from ignite.app.contracts.thread_repository import (
    ThreadRepository,
)
from ignite.app.contracts.user_repository import (
    UserRepository,
)
from ignite.app.events.event import Event
from ignite.app.events.reply_created import ReplyCreated
from ignite.app.events.ticket_message_created import TicketMessageCreated
from ignite.app.jobs.send_reply_posted_email import SendReplyPostedEmailJob
from ignite.app.jobs.send_ticket_reply_email import SendTicketReplyEmailJob
from ignite.app.notifications.notification import Notification


class NotifyReplyAuthor(EventListener):
    """Notify a thread's author when someone else replies to it.

    Attributes:
        jobs: Jobs to dispatch.
        notifier: Notifier delivering in-app notifications.
        threads: Thread repository.
        users: User repository.
    """

    def __init__(
        self,
        jobs: JobDispatcher,
        notifier: Notifier,
        threads: ThreadRepository,
        users: UserRepository,
    ) -> None:
        """Store the job dispatcher, notifier and repositories.

        Args:
            jobs: Jobs to dispatch.
            notifier: Notifier delivering in-app notifications.
            threads: Thread repository.
            users: User repository.
        """
        self.jobs = jobs
        self.notifier = notifier
        self.threads = threads
        self.users = users

    async def handle(self, event: Event) -> None:
        """Notify the thread author or ticket participant of a new response.

        Args:
            event: Event being handled.
        """
        if isinstance(event, TicketMessageCreated):
            if event.is_internal or event.recipient_id is None:
                return
            recipient = await self.users.find(event.recipient_id)
            if recipient is None or recipient.id == event.user_id:
                return
            await self.notifier.notify(
                Notification(
                    recipient=recipient.email,
                    message=(
                        f"New message on support ticket #{event.ticket_id}."
                    ),
                ),
            )
            await self.jobs.dispatch(
                SendTicketReplyEmailJob(
                    email=recipient.email,
                    ticket_id=event.ticket_id,
                ),
            )
            return
        if not isinstance(event, ReplyCreated):
            return
        thread = await self.threads.find(event.thread_id)
        if thread is None or thread.user_id == event.user_id:
            return
        author = await self.users.find(thread.user_id)
        if author is None:
            return
        await self.notifier.notify(
            Notification(
                recipient=author.email,
                message=f"New reply on {thread.title}.",
            ),
        )
        await self.jobs.dispatch(
            SendReplyPostedEmailJob(
                email=author.email,
                thread_title=thread.title,
                thread_id=thread.id,
            ),
        )
