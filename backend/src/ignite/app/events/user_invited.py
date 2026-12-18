"""User invited event.

This module implements the user invited event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserInvited(Event):
    """An administrator created an account and invited its owner.

    Attributes:
        user_id: Identifier of the user.
        name: Name of the record.
        email: Email address.
        token: Raw password setup token for the invitation link.
    """

    user_id: int
    name: str
    email: str
    token: str
