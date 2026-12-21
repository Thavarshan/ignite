"""Delete reply action.

This module implements the delete reply action.
"""

from ignite.app.contracts.reply_manager import (
    ReplyManager,
)


class DeleteReplyAction:
    """Delete a reply by identifier.

    Attributes:
        replies: Reply manager.
    """

    def __init__(self, replies: ReplyManager) -> None:
        """Store the reply manager.

        Args:
            replies: Reply manager.
        """
        self.replies: ReplyManager = replies

    async def execute(self, reply_id: int) -> None:
        """Delete the reply with ``reply_id``.

        Args:
            reply_id: Identifier of the reply.
        """
        await self.replies.delete(reply_id)
