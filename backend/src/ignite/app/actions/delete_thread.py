"""Delete thread action.

This module implements the delete thread action.
"""

from ignite.app.contracts.thread_manager import (
    ThreadManager,
)


class DeleteThreadAction:
    """Delete a thread by identifier.

    Attributes:
        threads: Thread manager.
    """

    def __init__(self, threads: ThreadManager) -> None:
        """Store the thread manager.

        Args:
            threads: Thread manager.
        """
        self.threads: ThreadManager = threads

    async def execute(self, thread_id: int) -> None:
        """Delete the thread with ``thread_id``.

        Args:
            thread_id: Identifier of the thread.
        """
        await self.threads.delete(thread_id)
