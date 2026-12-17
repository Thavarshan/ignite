"""Reply repository contract.

This module implements the reply repository contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.reply import Reply
    from ignite.app.pagination.page import Page


@runtime_checkable
class ReplyRepository(Protocol):
    """Persistence operations for forum replies.

    Implementations of this protocol provide these operations.
    """

    async def find(
        self,
        identifier: int,
        *,
        for_update: bool = False,
    ) -> Reply | None:
        """Return the reply with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The reply with ``identifier`` or ``None``.
        """
        ...

    async def all(self, page: Page | None = None) -> Sequence[Reply]:
        """Return the records, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every record.

        Returns:
            The records, ordered by identifier.
        """
        ...

    async def first(self) -> Reply | None:
        """Return the first reply, if any.

        Returns:
            The first reply, if any.
        """
        ...

    async def for_thread(
        self,
        thread_id: int,
        *,
        page: Page | None = None,
    ) -> Sequence[Reply]:
        """Return the replies in the thread with ``thread_id``.

        Args:
            thread_id: Identifier of the thread.
            page: Window to return, or ``None`` for every reply.

        Returns:
            The replies in the thread, oldest first.
        """
        ...

    async def add(self, instance: Reply) -> Reply:
        """Persist and return ``instance``.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance``.
        """
        ...

    async def save(self, instance: Reply) -> Reply:
        """Flush changes to ``instance`` and return it.

        Args:
            instance: Model instance to persist.

        Returns:
            Changes to ``instance`` and return it.
        """
        ...

    async def delete(self, instance: Reply) -> None:
        """Delete ``instance``.

        Args:
            instance: Model instance to persist.
        """
        ...
