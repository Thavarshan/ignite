"""Create reply action.

This module implements the create reply action.
"""

from ignite.app.contracts.reply_manager import (
    ReplyManager,
)
from ignite.app.models.reply import Reply


class CreateReplyAction:
    """Create a reply from values supplied by any delivery layer.

    Attributes:
        replies: Reply manager.
    """

    def __init__(self, replies: ReplyManager) -> None:
        """Store the reply manager.

        Args:
            replies: Reply manager.
        """
        self.replies: ReplyManager = replies

    async def execute(
        self,
        *,
        thread_id: int,
        user_id: int,
        body: str,
    ) -> Reply:
        """Create and return a reply.

        Args:
            thread_id: Identifier of the thread.
            user_id: Identifier of the user posting the reply.
            body: Body text of the reply.

        Returns:
            A reply.
        """
        return await self.replies.create(
            thread_id=thread_id,
            user_id=user_id,
            body=body,
        )
