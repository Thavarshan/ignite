"""Channel service.

This module implements the channel service.
"""

from collections.abc import Sequence

from ignite.app.concerns import DispatchesEvents
from ignite.app.contracts.channel_manager import ChannelManager
from ignite.app.contracts.channel_repository import (
    ChannelRepository,
)
from ignite.app.contracts.event_dispatcher import (
    EventDispatcher,
)
from ignite.app.events import ChannelCreated, ChannelDeleted, ChannelUpdated
from ignite.app.exceptions import (
    ChannelNotFoundError,
    ChannelSlugAlreadyTakenError,
    ReservedChannelError,
)
from ignite.app.models.channel import Channel
from ignite.app.pagination.page import Page
from ignite.app.support.lookup import require_found
from ignite.app.support.slug import unique_slug
from ignite.app.support.support_threads import SUPPORT_CHANNEL_SLUG
from ignite.app.support.transactions import translating_integrity_errors


class ChannelService(DispatchesEvents, ChannelManager):
    """Business logic for managing forum channels.

    Attributes:
        channels: Channel repository.
        events: Event dispatcher.
    """

    def __init__(
        self,
        channels: ChannelRepository,
        events: EventDispatcher,
    ) -> None:
        """Store the channel repository and event dispatcher.

        Args:
            channels: Channel repository.
            events: Event dispatcher.
        """
        self.channels: ChannelRepository = channels
        self.events: EventDispatcher = events

    async def list(self, page: Page | None = None) -> Sequence[Channel]:
        """Return the channels, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every channel.

        Returns:
            The channels, ordered by identifier.
        """
        return await self.channels.all(page)

    async def first(self) -> Channel:
        """Return the first channel, raising when none exist.

        Returns:
            The first channel, raising when none exist.
        """
        return require_found(
            await self.channels.first(),
            ChannelNotFoundError,
        )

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
        return require_found(
            await self.channels.find(channel_id, for_update=for_update),
            lambda: ChannelNotFoundError(channel_id),
        )

    async def get_by_slug(
        self,
        slug: str,
        *,
        for_update: bool = False,
    ) -> Channel:
        """Return the channel with ``slug``.

        Args:
            slug: Slug of the channel.
            for_update: Lock the row until the transaction ends.

        Returns:
            The channel with ``slug``.
        """
        channel = require_found(
            await self.channels.find_by_slug(slug),
            ChannelNotFoundError,
        )
        return await self.get(channel.id, for_update=for_update)

    async def create(
        self,
        *,
        name: str,
        description: str | None = None,
        user_id: int,
    ) -> Channel:
        """Create a channel with a slug generated from ``name``.

        Args:
            name: Name of the record.
            description: Description of the channel.
            user_id: Identifier of the user creating the channel.

        Returns:
            A new channel with a generated slug.
        """
        slug = await unique_slug(
            name,
            self.channels.slug_exists,
            fallback="channel",
        )
        channel = Channel(
            name=name,
            slug=slug,
            description=description,
            user_id=user_id,
        )
        channel = await self._save(channel)
        await self.dispatch(
            ChannelCreated(
                channel_id=channel.id,
                name=channel.name,
                slug=channel.slug,
                user_id=channel.user_id,
            ),
        )
        return channel

    async def update(
        self,
        channel_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Channel:
        """Update the channel with ``channel_id``.

        Renaming a channel regenerates its slug while keeping it unique,
        except for the reserved support channel, whose slug is locked.

        Args:
            channel_id: Identifier of the channel.
            name: Name of the record.
            description: Description of the channel.

        Returns:
            The updated channel.
        """
        channel = await self.get(channel_id)
        if name is not None:
            channel.name = name
            if channel.slug != SUPPORT_CHANNEL_SLUG:
                channel.slug = await unique_slug(
                    name,
                    self.channels.slug_exists,
                    fallback="channel",
                    current=channel.slug,
                )
        if description is not None:
            channel.description = description
        channel = await self._save(channel)
        await self.dispatch(
            ChannelUpdated(
                channel_id=channel.id,
                name=channel.name,
                slug=channel.slug,
                user_id=channel.user_id,
            ),
        )
        return channel

    async def delete(self, channel_id: int) -> None:
        """Delete the channel with ``channel_id``.

        Args:
            channel_id: Identifier of the channel.

        Raises:
            ReservedChannelError: The channel is the reserved support channel.
        """
        channel = await self.get(channel_id)
        if channel.slug == SUPPORT_CHANNEL_SLUG:
            raise ReservedChannelError
        await self.channels.delete(channel)
        await self.dispatch(
            ChannelDeleted(
                channel_id=channel_id,
                name=channel.name,
                slug=channel.slug,
                user_id=channel.user_id,
            ),
        )

    async def _save(self, channel: Channel) -> Channel:
        """Save ``channel``, mapping a duplicate-slug race to a conflict."""
        async with translating_integrity_errors(
            lambda: ChannelSlugAlreadyTakenError(channel.slug),
        ):
            return await self.channels.save(channel)
