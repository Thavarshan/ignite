"""Send password reset email job.

The worker creates the raw token only when it is ready to send the message.
"""

from __future__ import annotations

import math
from urllib.parse import quote

from ignite.app.contracts.mailer import Mailer  # noqa: TC001
from ignite.app.contracts.user_manager import UserManager  # noqa: TC001
from ignite.app.enums.queue import Queue
from ignite.app.exceptions import UserNotFoundError
from ignite.app.jobs.job import Job
from ignite.app.mail.password_reset import PasswordResetMail
from ignite.app.support.repository import Config  # noqa: TC001


class SendPasswordResetEmailJob(Job):
    """Generate reset mail without storing its raw token in the queue.

    Only the target user ID is persisted in the queued job payload.
    """

    queue = Queue.MAIL
    tries = 3
    backoff = (5.0, 30.0, 120.0)

    user_id: int

    async def handle(
        self,
        mailer: Mailer,
        users: UserManager,
        config: Config,
    ) -> None:
        """Issue a fresh token and send its link to the account owner.

        Args:
            mailer: Transport that sends the reset message.
            users: Manager that issues reset tokens and loads users.
            config: Application URL and token lifetime settings.
        """
        try:
            user = await users.get(self.user_id)
        except UserNotFoundError:
            return
        if user.invitation_pending:
            return

        token = await users.issue_password_reset_token(user.id)
        ttl = config.require_int("auth.password_reset.ttl_seconds")
        base = config.require_str("app.web_url").rstrip("/")
        link = f"{base}/reset-password?token={quote(token, safe='')}"
        await mailer.send(
            PasswordResetMail.for_user(
                name=user.name,
                email=user.email,
                link=link,
                expires_in_minutes=max(1, math.ceil(ttl / 60)),
            ),
        )
