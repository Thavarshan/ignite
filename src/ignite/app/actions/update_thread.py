"""Update thread action.

This module implements the update thread action.
"""

from ignite.app.contracts.thread_manager import (
    ThreadManager,
)
from ignite.app.models.thread import Thread


class UpdateThreadAction:
    """Update a thread from values supplied by any delivery layer.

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
        thread_id: int,
        *,
        title: str | None = None,
        body: str | None = None,
    ) -> Thread:
        """Update and return the thread.

        Args:
            thread_id: Identifier of the thread.
            title: Title of the thread.
            body: Body text of the opening post.

        Returns:
            The thread.
        """
        return await self.threads.update(
            thread_id,
            title=title,
            body=body,
        )
