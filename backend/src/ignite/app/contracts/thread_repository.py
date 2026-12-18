"""Thread repository contract.

This module implements the thread repository contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.thread import Thread
    from ignite.app.pagination.page import Page


@runtime_checkable
class ThreadRepository(Protocol):
    """Persistence operations for forum threads.

    Implementations of this protocol provide these operations.
    """

    async def find(
        self,
        identifier: int,
        *,
        for_update: bool = False,
    ) -> Thread | None:
        """Return the thread with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The thread with ``identifier`` or ``None``.
        """
        ...

    async def find_by_slug(self, slug: str) -> Thread | None:
        """Return the thread with ``slug`` or ``None``.

        Args:
            slug: Slug to look up.

        Returns:
            The thread with ``slug`` or ``None``.
        """
        ...

    async def all(self, page: Page | None = None) -> Sequence[Thread]:
        """Return the records, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every record.

        Returns:
            The records, ordered by identifier.
        """
        ...

    async def for_channel(
        self,
        channel_id: int,
        *,
        page: Page | None = None,
        visible_to: int | None = None,
    ) -> Sequence[Thread]:
        """Return the threads in the channel with ``channel_id``.

        Args:
            channel_id: Identifier of the channel.
            page: Window to return, or ``None`` for every thread.
            visible_to: Identifier of a user who may only see the threads
                they opened or were assigned, or ``None`` for every thread.

        Returns:
            The threads in the channel visible to the user, newest first.
        """
        ...

    async def lock_assignments(self, channel_id: int) -> None:
        """Serialize assignment decisions for the channel until commit.

        Takes a transaction-scoped lock, so a second request that assigns a
        thread in the same channel waits for the first to commit and then
        counts its thread.

        Args:
            channel_id: Identifier of the channel.
        """
        ...

    async def assignment_counts(self, channel_id: int) -> dict[int, int]:
        """Return how many threads in the channel each user is assigned.

        Args:
            channel_id: Identifier of the channel.

        Returns:
            Assigned thread count keyed by user identifier.
        """
        ...

    async def slug_exists(self, slug: str) -> bool:
        """Report whether ``slug`` is already taken.

        Args:
            slug: Slug to look up.

        Returns:
            Whether the condition holds.
        """
        ...

    async def add(self, instance: Thread) -> Thread:
        """Persist and return ``instance``.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance``.
        """
        ...

    async def save(self, instance: Thread) -> Thread:
        """Flush changes to ``instance`` and return it.

        Args:
            instance: Model instance to persist.

        Returns:
            Changes to ``instance`` and return it.
        """
        ...

    async def delete(self, instance: Thread) -> None:
        """Delete ``instance``.

        Args:
            instance: Model instance to persist.
        """
        ...
