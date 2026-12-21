"""Create thread action.

This module implements the create thread action.
"""

from ignite.app.contracts.thread_manager import (
    ThreadManager,
)
from ignite.app.models.thread import Thread


class CreateThreadAction:
    """Create a thread from values supplied by any delivery layer.

    Attributes:
        threads: Thread manager.
    """

    def __init__(self, threads: ThreadManager) -> None:
        """Store the thread manager.

        Args:
            threads: Thread manager.
        """
        self.threads: ThreadManager = threads

    async def execute(
        self,
        *,
        channel_id: int,
        user_id: int,
        title: str,
        body: str,
    ) -> Thread:
        """Create and return a thread.

        Args:
            channel_id: Identifier of the channel.
            user_id: Identifier of the user opening the thread.
            title: Title of the thread.
            body: Body text of the opening post.

        Returns:
            A thread.
        """
        return await self.threads.create(
            channel_id=channel_id,
            user_id=user_id,
            title=title,
            body=body,
        )
