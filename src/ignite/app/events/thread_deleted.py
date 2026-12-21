"""Thread deleted event.

This module implements the thread deleted event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class ThreadDeleted(Event):
    """A forum thread was deleted.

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
