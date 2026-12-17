"""Channel created event.

This module implements the channel created event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class ChannelCreated(Event):
    """A new forum channel was created.

    Attributes:
        channel_id: Id
        name: Name of the record
        slug: Unique slug identifying the channel
        user_id: Identifier of the user who created the channel
    """

    channel_id: int
    name: str
    slug: str
    user_id: int
