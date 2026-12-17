"""Thread updated event.

This module implements the thread updated event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class ThreadUpdated(Event):
    """A forum thread was updated.

    Attributes:
        thread_id: Id
        title: Title of the thread
        slug: Unique slug identifying the thread
        channel_id: Identifier of the channel
        user_id: Identifier of the user who opened the thread
    """

    thread_id: int
    title: str
    slug: str
    channel_id: int
    user_id: int
