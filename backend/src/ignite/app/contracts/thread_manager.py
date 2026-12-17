"""Thread manager contract.

This module implements the thread manager contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.thread import Thread
    from ignite.app.pagination.page import Page


@runtime_checkable
class ThreadManager(Protocol):
    """Application operations for managing threads.

    Implementations of this protocol provide these operations.
    """

    async def list(
        self,
        channel_id: int,
        user_id: int,
        page: Page | None = None,
    ) -> Sequence[Thread]:
        """Return threads in ``channel_id`` visible to ``user_id``.

        Threads in the support channel are visible only to their
        creator, their assigned agent, and administrators.

        Args:
            channel_id: Identifier of the channel.
            user_id: Identifier of the viewing user.
            page: Window to return, or ``None`` for every visible thread.

        Returns:
            The visible threads in the channel, newest first.
        """
        ...

    async def first(self) -> Thread:
        """Return the first thread, raising when none exist.

        Returns:
            The first thread, raising when none exist.
        """
        ...

    async def get(
        self,
        thread_id: int,
        user_id: int,
        *,
        for_update: bool = False,
    ) -> Thread:
        """Return the thread with ``thread_id`` visible to ``user_id``.

        Args:
            thread_id: Identifier of the thread.
            user_id: Identifier of the viewing user.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The thread with ``thread_id``.
        """
        ...

    async def get_by_slug(
        self,
        slug: str,
        user_id: int,
        *,
        for_update: bool = False,
    ) -> Thread:
        """Return the thread with ``slug`` visible to ``user_id``.

        Args:
            slug: Slug of the thread.
            user_id: Identifier of the viewing user.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The thread with ``slug`` visible to ``user_id``.
        """
        ...

    async def create(
        self,
        *,
        channel_id: int,
        user_id: int,
        title: str,
        body: str,
    ) -> Thread:
        """Create and return a thread with a generated slug.

        Args:
            channel_id: Identifier of the channel.
            user_id: Identifier of the user opening the thread.
            title: Title of the thread.
            body: Body text of the opening post.

        Returns:
            A new thread with a generated slug.
        """
        ...

    async def update(
        self,
        thread_id: int,
        *,
        title: str | None = None,
        body: str | None = None,
    ) -> Thread:
        """Update and return the thread with ``thread_id``.

        Args:
            thread_id: Identifier of the thread.
            title: Title of the thread.
            body: Body text of the opening post.

        Returns:
            The updated thread.
        """
        ...

    async def delete(self, thread_id: int) -> None:
        """Delete the thread with ``thread_id``.

        Args:
            thread_id: Identifier of the thread.
        """
        ...
