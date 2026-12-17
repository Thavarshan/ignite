"""Mail job base class.

This module implements the base class for queued jobs that deliver mail.
"""

from abc import abstractmethod

from ignite.app.contracts.mailer import Mailer
from ignite.app.enums.queue import Queue
from ignite.app.jobs.job import Job
from ignite.app.mail.message import MailMessage


class MailJob(Job):
    """Queued job that delivers one mail message.

    Subclasses declare the data their message needs as fields and build
    the message in ``message``.
    """

    queue = Queue.MAIL
    tries = 3
    backoff = (5.0, 30.0, 120.0)

    async def handle(self, mailer: Mailer) -> None:
        """Deliver the message built by ``message``.

        Args:
            mailer: Mailer implementation.
        """
        await mailer.send(self.message())

    @abstractmethod
    def message(self) -> MailMessage:
        """Build the message to deliver.

        Returns:
            The message to deliver.
        """
