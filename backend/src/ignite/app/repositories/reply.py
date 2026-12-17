"""SQLAlchemy reply repository.

This module implements the sQLAlchemy reply repository.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from ignite.app.contracts.reply_repository import ReplyRepository
from ignite.app.models.reply import Reply
from ignite.app.repositories.pagination import paginate
from ignite.app.repositories.repository import Repository

if TYPE_CHECKING:
    from ignite.app.pagination.page import Page


class SqlReplyRepository(Repository[Reply], ReplyRepository):
    """SQLAlchemy persistence operations for replies.

    Implements the reply repository contract on the request-scoped session.
    """

    model = Reply

    async def for_thread(
        self,
        thread_id: int,
        *,
        page: Page | None = None,
    ) -> list[Reply]:
        """Return the replies in the thread with ``thread_id``.

        Args:
            thread_id: Identifier of the thread.
            page: Window to return, or ``None`` for every reply.

        Returns:
            The replies in the thread, oldest first.
        """
        statement = paginate(
            select(Reply)
            .where(Reply.thread_id == thread_id)
            .order_by(Reply.created_at.asc(), Reply.id.asc()),
            page,
        )
        result = await self.session.scalars(statement)
        return list(result.all())
