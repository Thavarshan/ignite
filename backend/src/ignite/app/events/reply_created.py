"""Reply created event.

This module implements the reply created event.
"""

from dataclasses import dataclass

from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class ReplyCreated(Event):
    """A new reply was posted in a thread.

    Attributes:
        reply_id: Id
        thread_id: Identifier of the thread
        user_id: Identifier of the user who posted the reply
    """

    reply_id: int
    thread_id: int
    user_id: int
