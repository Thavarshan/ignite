"""SQLAlchemy channel repository.

This module implements the sQLAlchemy channel repository.
"""

from __future__ import annotations

from sqlalchemy import select

from ignite.app.contracts.channel_repository import ChannelRepository
from ignite.app.models.channel import Channel
from ignite.app.repositories.repository import Repository


class SqlChannelRepository(Repository[Channel], ChannelRepository):
    """SQLAlchemy persistence operations for channels.

    Implements the channel repository contract on the request-scoped session.
    """

    model = Channel

    async def find_by_slug(self, slug: str) -> Channel | None:
        """Return the channel with ``slug`` or ``None``.

        Args:
            slug: Slug to look up.

        Returns:
            The channel with ``slug`` or ``None``.
        """
        result = await self.session.scalars(
            select(Channel).where(Channel.slug == slug),
        )
        return result.one_or_none()

    async def slug_exists(self, slug: str) -> bool:
        """Report whether ``slug`` is already taken.

        Args:
            slug: Slug to look up.

        Returns:
            Whether the condition holds.
        """
        return await self.find_by_slug(slug) is not None
