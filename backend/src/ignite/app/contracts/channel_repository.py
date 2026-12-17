"""Channel repository contract.

This module implements the channel repository contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.channel import Channel
    from ignite.app.pagination.page import Page


@runtime_checkable
class ChannelRepository(Protocol):
    """Persistence operations for forum channels.

    Implementations of this protocol provide these operations.
    """

    async def find(
        self,
        identifier: int,
        *,
        for_update: bool = False,
    ) -> Channel | None:
        """Return the channel with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The channel with ``identifier`` or ``None``.
        """
        ...

    async def find_by_slug(self, slug: str) -> Channel | None:
        """Return the channel with ``slug`` or ``None``.

        Args:
            slug: Slug to look up.

        Returns:
            The channel with ``slug`` or ``None``.
        """
        ...

    async def all(self, page: Page | None = None) -> Sequence[Channel]:
        """Return the records, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every record.

        Returns:
            The records, ordered by identifier.
        """
        ...

    async def first(self) -> Channel | None:
        """Return the first channel, if any.

        Returns:
            The first channel, if any.
        """
        ...

    async def add(self, instance: Channel) -> Channel:
        """Persist and return ``instance``.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance``.
        """
        ...

    async def save(self, instance: Channel) -> Channel:
        """Flush changes to ``instance`` and return it.

        Args:
            instance: Model instance to persist.

        Returns:
            Changes to ``instance`` and return it.
        """
        ...

    async def delete(self, instance: Channel) -> None:
        """Delete ``instance``.

        Args:
            instance: Model instance to persist.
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
