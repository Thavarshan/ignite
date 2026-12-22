"""Password changed event.

This event records a password update without carrying the password or token.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class PasswordChanged(Event):
    """A user's password was changed without exposing the password itself.

    Attributes:
        user_id: User whose password changed.
        method: Safe identifier for how the password was changed.
    """

    user_id: int
    method: str
