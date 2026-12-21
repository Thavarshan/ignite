"""Update reply action.

This module implements the update reply action.
"""

from ignite.app.contracts.reply_manager import (
    ReplyManager,
)
from ignite.app.models.reply import Reply


class UpdateReplyAction:
    """Update a reply from values supplied by any delivery layer.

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
        reply_id: int,
        *,
        body: str | None = None,
    ) -> Reply:
        """Update and return the reply.

        Args:
            reply_id: Identifier of the reply.
            body: Body text of the reply.

        Returns:
            The reply.
        """
        return await self.replies.update(
            reply_id,
            body=body,
        )
