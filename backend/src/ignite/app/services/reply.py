"""Reply service.

This module implements the reply service.
"""

from collections.abc import Sequence

from ignite.app.concerns import DispatchesEvents
from ignite.app.contracts.channel_repository import (
    ChannelRepository,
)
from ignite.app.contracts.event_dispatcher import (
    EventDispatcher,
)
from ignite.app.contracts.reply_manager import ReplyManager
from ignite.app.contracts.reply_repository import (
    ReplyRepository,
)
from ignite.app.contracts.role_repository import (
    RoleRepository,
)
from ignite.app.contracts.thread_repository import (
    ThreadRepository,
)
from ignite.app.events import ReplyCreated, ReplyDeleted, ReplyUpdated
from ignite.app.exceptions import ReplyNotFoundError, ThreadNotFoundError
from ignite.app.models.reply import Reply
from ignite.app.models.thread import Thread
from ignite.app.pagination.page import Page
from ignite.app.support.lookup import require_found
from ignite.app.support.support_threads import (
    is_thread_visible,
)


class ReplyService(DispatchesEvents, ReplyManager):
    """Business logic for managing forum replies.

    Attributes:
        replies: Reply repository.
        threads: Thread repository.
        channels: Channel repository.
        roles: Role repository.
        events: Event dispatcher.
    """

    def __init__(
        self,
        replies: ReplyRepository,
        threads: ThreadRepository,
        channels: ChannelRepository,
        roles: RoleRepository,
        events: EventDispatcher,
    ) -> None:
        """Store the reply, thread, channel and role repositories.

        Args:
            replies: Reply repository.
            threads: Thread repository.
            channels: Channel repository.
            roles: Role repository.
            events: Event dispatcher.
        """
        self.replies: ReplyRepository = replies
        self.threads: ThreadRepository = threads
        self.channels: ChannelRepository = channels
        self.roles: RoleRepository = roles
        self.events: EventDispatcher = events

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
        await self._scoped_thread(thread_id, user_id)
        return await self.replies.for_thread(thread_id, page=page)

    async def first(self) -> Reply:
        """Return the first reply, raising when none exist.

        Returns:
            The first reply, raising when none exist.
        """
        return require_found(
            await self.replies.first(),
            ReplyNotFoundError,
        )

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
        reply = await self._get(reply_id, for_update=for_update)
        await self._scoped_thread(reply.thread_id, user_id)
        return reply

    async def _get(
        self,
        reply_id: int,
        *,
        for_update: bool = False,
    ) -> Reply:
        """Return the reply with ``reply_id`` without scoping."""
        return require_found(
            await self.replies.find(reply_id, for_update=for_update),
            lambda: ReplyNotFoundError(reply_id),
        )

    async def create(
        self,
        *,
        thread_id: int,
        user_id: int,
        body: str,
    ) -> Reply:
        """Create a reply in the thread with ``thread_id``.

        Args:
            thread_id: Identifier of the thread.
            user_id: Identifier of the user posting the reply.
            body: Body text of the reply.

        Returns:
            A new reply.
        """
        await self._scoped_thread(thread_id, user_id)
        reply = Reply(
            thread_id=thread_id,
            user_id=user_id,
            body=body,
        )
        reply = await self.replies.save(reply)
        await self.dispatch(
            ReplyCreated(
                reply_id=reply.id,
                thread_id=reply.thread_id,
                user_id=reply.user_id,
            ),
        )
        return reply

    async def update(
        self,
        reply_id: int,
        *,
        body: str | None = None,
    ) -> Reply:
        """Update the reply with ``reply_id``.

        Args:
            reply_id: Identifier of the reply.
            body: Body text of the reply.

        Returns:
            The updated reply.
        """
        reply = await self._get(reply_id)
        if body is not None:
            reply.body = body
        reply = await self.replies.save(reply)
        await self.dispatch(
            ReplyUpdated(
                reply_id=reply.id,
                thread_id=reply.thread_id,
                user_id=reply.user_id,
            ),
        )
        return reply

    async def delete(self, reply_id: int) -> None:
        """Delete the reply with ``reply_id``.

        Args:
            reply_id: Identifier of the reply.
        """
        reply = await self._get(reply_id)
        await self.replies.delete(reply)
        await self.dispatch(
            ReplyDeleted(
                reply_id=reply_id,
                thread_id=reply.thread_id,
                user_id=reply.user_id,
            ),
        )

    async def _scoped_thread(
        self,
        thread_id: int,
        user_id: int,
    ) -> Thread:
        """Return the thread when visible to ``user_id``.

        Support threads are visible only to their creator, their
        assigned agent, and administrators; other threads are
        visible to every user. Invisible support threads raise
        as missing so their existence is not leaked.

        Args:
            thread_id: Identifier of the thread.
            user_id: Identifier of the viewing user.

        Returns:
            The thread visible to the user.
        """
        thread = require_found(
            await self.threads.find(thread_id),
            lambda: ThreadNotFoundError(thread_id),
        )
        if not await is_thread_visible(
            thread,
            user_id,
            self.channels,
            self.roles,
        ):
            raise ThreadNotFoundError(thread_id)
        return thread
