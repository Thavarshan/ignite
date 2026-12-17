"""Thread service.

This module implements the thread service.
"""

from collections.abc import Sequence

from ignite.app.concerns import DispatchesEvents
from ignite.app.contracts.channel_repository import (
    ChannelRepository,
)
from ignite.app.contracts.event_dispatcher import (
    EventDispatcher,
)
from ignite.app.contracts.role_repository import (
    RoleRepository,
)
from ignite.app.contracts.thread_manager import ThreadManager
from ignite.app.contracts.thread_repository import (
    ThreadRepository,
)
from ignite.app.enums.role import Role as RoleName
from ignite.app.events import ThreadCreated, ThreadDeleted, ThreadUpdated
from ignite.app.exceptions import (
    ChannelNotFoundError,
    ThreadNotFoundError,
    ThreadSlugAlreadyTakenError,
)
from ignite.app.models.channel import Channel
from ignite.app.models.thread import Thread
from ignite.app.pagination.page import Page
from ignite.app.support.lookup import require_found
from ignite.app.support.slug import unique_slug
from ignite.app.support.support_threads import (
    SUPPORT_CHANNEL_SLUG,
    is_thread_visible,
    least_loaded_agent,
)
from ignite.app.support.transactions import translating_integrity_errors


class ThreadService(DispatchesEvents, ThreadManager):
    """Business logic for managing forum threads.

    Attributes:
        threads: Thread repository.
        channels: Channel repository.
        roles: Role repository.
        events: Event dispatcher.
    """

    def __init__(
        self,
        threads: ThreadRepository,
        channels: ChannelRepository,
        roles: RoleRepository,
        events: EventDispatcher,
    ) -> None:
        """Store the thread, channel and role repositories and dispatcher.

        Args:
            threads: Thread repository.
            channels: Channel repository.
            roles: Role repository.
            events: Event dispatcher.
        """
        self.threads: ThreadRepository = threads
        self.channels: ChannelRepository = channels
        self.roles: RoleRepository = roles
        self.events: EventDispatcher = events

    async def list(
        self,
        channel_id: int,
        user_id: int,
        page: Page | None = None,
    ) -> Sequence[Thread]:
        """Return threads in ``channel_id`` visible to ``user_id``.

        Threads in the support channel are visible only to their
        creator, their assigned agent, and administrators. That rule is
        applied in the query, so pages contain only visible threads.

        Args:
            channel_id: Identifier of the channel.
            user_id: Identifier of the viewing user.
            page: Window to return, or ``None`` for every visible thread.

        Returns:
            The visible threads in the channel, newest first.
        """
        channel = await self._require_channel(channel_id)
        visible_to = None
        if channel.slug == SUPPORT_CHANNEL_SLUG and (
            RoleName.ADMIN.value not in await self._role_slugs(user_id)
        ):
            visible_to = user_id
        return await self.threads.for_channel(
            channel_id,
            page=page,
            visible_to=visible_to,
        )

    async def first(self) -> Thread:
        """Return the first thread, raising when none exist.

        Returns:
            The first thread, raising when none exist.
        """
        return require_found(
            await self.threads.first(),
            ThreadNotFoundError,
        )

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
        thread = await self._get(thread_id, for_update=for_update)
        if not await is_thread_visible(
            thread,
            user_id,
            self.channels,
            self.roles,
        ):
            raise ThreadNotFoundError(thread_id)
        return thread

    async def _get(
        self,
        thread_id: int,
        *,
        for_update: bool = False,
    ) -> Thread:
        """Return the thread with ``thread_id`` without scoping."""
        return require_found(
            await self.threads.find(thread_id, for_update=for_update),
            lambda: ThreadNotFoundError(thread_id),
        )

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
            for_update: Lock the row until the transaction ends.

        Returns:
            The thread with ``slug`` visible to ``user_id``.
        """
        thread = require_found(
            await self.threads.find_by_slug(slug),
            ThreadNotFoundError,
        )
        return await self.get(thread.id, user_id, for_update=for_update)

    async def create(
        self,
        *,
        channel_id: int,
        user_id: int,
        title: str,
        body: str,
    ) -> Thread:
        """Create a thread with a slug generated from ``title``.

        Args:
            channel_id: Identifier of the channel.
            user_id: Identifier of the user opening the thread.
            title: Title of the thread.
            body: Body text of the opening post.

        Returns:
            A new thread with a generated slug.
        """
        channel = await self._require_channel(channel_id)
        assigned_to_id = None
        if channel.slug == SUPPORT_CHANNEL_SLUG:
            assigned_to_id = await least_loaded_agent(
                channel.id,
                self.threads,
                self.roles,
            )
        slug = await unique_slug(
            title,
            self.threads.slug_exists,
            fallback="thread",
        )
        thread = Thread(
            channel_id=channel_id,
            user_id=user_id,
            title=title,
            slug=slug,
            body=body,
            assigned_to_id=assigned_to_id,
        )
        thread = await self._save(thread)
        await self.dispatch(
            ThreadCreated(
                thread_id=thread.id,
                title=thread.title,
                slug=thread.slug,
                channel_id=thread.channel_id,
                user_id=thread.user_id,
                assigned_to_id=thread.assigned_to_id,
            ),
        )
        return thread

    async def update(
        self,
        thread_id: int,
        *,
        title: str | None = None,
        body: str | None = None,
    ) -> Thread:
        """Update the thread with ``thread_id``.

        Changing the title regenerates the slug while keeping it unique.

        Args:
            thread_id: Identifier of the thread.
            title: Title of the thread.
            body: Body text of the opening post.

        Returns:
            The updated thread.
        """
        thread = await self._get(thread_id)
        if title is not None:
            thread.title = title
            thread.slug = await unique_slug(
                title,
                self.threads.slug_exists,
                fallback="thread",
                current=thread.slug,
            )
        if body is not None:
            thread.body = body
        thread = await self._save(thread)
        await self.dispatch(
            ThreadUpdated(
                thread_id=thread.id,
                title=thread.title,
                slug=thread.slug,
                channel_id=thread.channel_id,
                user_id=thread.user_id,
            ),
        )
        return thread

    async def delete(self, thread_id: int) -> None:
        """Delete the thread with ``thread_id``.

        Args:
            thread_id: Identifier of the thread.
        """
        thread = await self._get(thread_id)
        await self.threads.delete(thread)
        await self.dispatch(
            ThreadDeleted(
                thread_id=thread_id,
                title=thread.title,
                slug=thread.slug,
                channel_id=thread.channel_id,
                user_id=thread.user_id,
            ),
        )

    async def _require_channel(self, channel_id: int) -> Channel:
        """Return the channel or raise when it does not exist."""
        return require_found(
            await self.channels.find(channel_id),
            lambda: ChannelNotFoundError(channel_id),
        )

    async def _role_slugs(self, user_id: int) -> set[str]:
        """Return the slugs of the roles assigned to ``user_id``."""
        return {role.slug for role in await self.roles.for_user(user_id)}

    async def _save(self, thread: Thread) -> Thread:
        """Save ``thread``, mapping a duplicate-slug race to a conflict."""
        async with translating_integrity_errors(
            lambda: ThreadSlugAlreadyTakenError(thread.slug),
        ):
            return await self.threads.save(thread)
