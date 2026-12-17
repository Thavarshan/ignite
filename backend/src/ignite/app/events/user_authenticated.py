"""User authenticated event.

This module implements the user authenticated event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserAuthenticated(Event):
    """A user authenticated successfully.

    Attributes:
        user_id: Identifier of the user.
        email: Email address.
    """

    user_id: int
    email: str
