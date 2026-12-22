"""Password reset requested event.

The event carries only the account identifier for queued email delivery.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class PasswordResetRequested(Event):
    """A user requested a password reset.

    Only the user ID is stored in the event outbox; the raw reset token is
    generated later by the mail job.
    """

    user_id: int
