"""Reply manager contract.

This module implements the reply manager contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.reply import Reply
    from ignite.app.pagination.page import Page


@runtime_checkable
class ReplyManager(Protocol):
    """Application operations for managing replies.

    Implementations of this protocol provide these operations.
    """

    async def list(
        self,
        thread_id: int,
        user_id: int,
        page: Page | None = None,
    ) -> Sequence[Reply]:
        """Return replies in ``thread_id`` visible to ``user_id``.

        Args:
            thread_id: Identifier of the thread.
            user_id: Identifier of the viewing user.
            page: Window to return, or ``None`` for every reply.

        Returns:
            The replies in the thread, oldest first.
        """
        ...

    async def first(self) -> Reply:
        """Return the first reply, raising when none exist.

        Returns:
            The first reply, raising when none exist.
        """
        ...

    async def get(
        self,
        reply_id: int,
        user_id: int,
        *,
        for_update: bool = False,
    ) -> Reply:
        """Return the reply with ``reply_id`` visible to ``user_id``.

        Args:
            reply_id: Identifier of the reply.
            user_id: Identifier of the viewing user.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The reply with ``reply_id``.
        """
        ...

    async def create(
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
            A new reply.
        """
        ...

    async def update(
        self,
        reply_id: int,
        *,
        body: str | None = None,
    ) -> Reply:
        """Update and return the reply with ``reply_id``.

        Args:
            reply_id: Identifier of the reply.
            body: Body text of the reply.

        Returns:
            The updated reply.
        """
        ...

    async def delete(self, reply_id: int) -> None:
        """Delete the reply with ``reply_id``.

        Args:
            reply_id: Identifier of the reply.
        """
        ...
