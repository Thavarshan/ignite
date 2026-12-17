"""Thread created event.

This module implements the thread created event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class ThreadCreated(Event):
    """A new forum thread was opened.

    Attributes:
        thread_id: Id
        title: Title of the thread
        slug: Unique slug identifying the thread
        channel_id: Identifier of the channel
        user_id: Identifier of the user who opened the thread
        assigned_to_id: Identifier of the assigned agent, if any
    """

    thread_id: int
    title: str
    slug: str
    channel_id: int
    user_id: int
    assigned_to_id: int | None = None
