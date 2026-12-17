"""Channel manager contract.

This module implements the channel manager contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.channel import Channel
    from ignite.app.pagination.page import Page


@runtime_checkable
class ChannelManager(Protocol):
    """Application operations for managing channels.

    Implementations of this protocol provide these operations.
    """

    async def list(self, page: Page | None = None) -> Sequence[Channel]:
        """Return the channels, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every channel.

        Returns:
            The channels, ordered by identifier.
        """
        ...

    async def first(self) -> Channel:
        """Return the first channel, raising when none exist.

        Returns:
            The first channel, raising when none exist.
        """
        ...

    async def get(
        self,
        channel_id: int,
        *,
        for_update: bool = False,
    ) -> Channel:
        """Return the channel with ``channel_id``.

        Args:
            channel_id: Identifier of the channel.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The channel with ``channel_id``.
        """
        ...

    async def get_by_slug(
        self,
        slug: str,
        *,
        for_update: bool = False,
    ) -> Channel:
        """Return the channel with ``slug``.

        Args:
            slug: Slug of the channel.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The channel with ``slug``.
        """
        ...

    async def create(
        self,
        *,
        name: str,
        description: str | None = None,
        user_id: int,
    ) -> Channel:
        """Create and return a channel with a generated slug.

        Args:
            name: Name of the record.
            description: Description of the channel.
            user_id: Identifier of the user creating the channel.

        Returns:
            A new channel with a generated slug.
        """
        ...

    async def update(
        self,
        channel_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Channel:
        """Update and return the channel with ``channel_id``.

        Args:
            channel_id: Identifier of the channel.
            name: Name of the record.
            description: Description of the channel.

        Returns:
            The updated channel.
        """
        ...

    async def delete(self, channel_id: int) -> None:
        """Delete the channel with ``channel_id``.

        Args:
            channel_id: Identifier of the channel.
        """
        ...
