"""Thread controller.

This module implements the thread controller.
"""

from typing import Annotated

from dishka import FromDishka
from fastapi import Query

from ignite.app.actions.create_thread import CreateThreadAction
from ignite.app.actions.delete_thread import DeleteThreadAction
from ignite.app.actions.update_thread import UpdateThreadAction
from ignite.app.contracts.channel_manager import ChannelManager
from ignite.app.contracts.thread_manager import ThreadManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.paginate import PaginateRequest
from ignite.app.http.requests.store_thread import StoreThreadRequest
from ignite.app.http.requests.update_thread import UpdateThreadRequest
from ignite.app.http.resources.thread import ThreadResource
from ignite.app.http.resources.threads import ThreadsResource
from ignite.app.models.user import User
from ignite.app.policies.thread import ThreadPolicy


class ThreadController(Controller):
    """Handle forum thread requests.

    The forum thread requests is handled.
    """

    async def index(
        self,
        channel_slug: str,
        current: FromDishka[User],
        channels: FromDishka[ChannelManager],
        threads: FromDishka[ThreadManager],
        page: Annotated[PaginateRequest, Query()],
        policy: FromDishka[ThreadPolicy],
    ) -> ThreadsResource:
        """List one page of the threads in a channel.

        Args:
            channel_slug: Slug of the channel.
            current: Authenticated user.
            channels: Channel manager.
            threads: Thread manager.
            page: Pagination query parameters.
            policy: ThreadPolicy used for authorization.

        Returns:
            The requested page of visible threads.
        """
        self.authorize(policy.view_any(current))
        channel = await channels.get_by_slug(channel_slug)
        return ThreadsResource(
            data=[
                ThreadResource.model_validate(thread)
                for thread in await threads.list(
                    channel.id, current.id, page.page()
                )
            ],
        )

    async def show(
        self,
        thread_slug: str,
        current: FromDishka[User],
        threads: FromDishka[ThreadManager],
        policy: FromDishka[ThreadPolicy],
    ) -> ThreadResource:
        """Show a thread.

        Args:
            thread_slug: Slug of the thread.
            current: Authenticated user.
            threads: Thread manager.
            policy: ThreadPolicy used for authorization.

        Returns:
            The thread.
        """
        record = await threads.get_by_slug(thread_slug, current.id)
        self.authorize(policy.view(current, record))
        return ThreadResource.model_validate(record)

    async def store(
        self,
        channel_slug: str,
        request: StoreThreadRequest,
        current: FromDishka[User],
        channels: FromDishka[ChannelManager],
        action: FromDishka[CreateThreadAction],
        policy: FromDishka[ThreadPolicy],
    ) -> ThreadResource:
        """Create a thread in a channel.

        Args:
            channel_slug: Slug of the channel.
            request: Incoming HTTP request.
            current: Authenticated user.
            channels: Channel manager.
            action: Action to perform.
            policy: ThreadPolicy used for authorization.

        Returns:
            The created thread.
        """
        self.authorize(policy.create(current))
        channel = await channels.get_by_slug(channel_slug)
        return ThreadResource.model_validate(
            await action.execute(
                channel_id=channel.id,
                user_id=current.id,
                title=request.title,
                body=request.body,
            ),
        )

    async def update(
        self,
        thread_slug: str,
        current: FromDishka[User],
        threads: FromDishka[ThreadManager],
        request: UpdateThreadRequest,
        action: FromDishka[UpdateThreadAction],
        policy: FromDishka[ThreadPolicy],
    ) -> ThreadResource:
        """Update a thread.

        Args:
            thread_slug: Slug of the thread.
            current: Authenticated user.
            threads: Thread manager.
            request: Incoming HTTP request.
            action: Action to perform.
            policy: ThreadPolicy used for authorization.

        Returns:
            The updated thread.
        """
        record = await threads.get_by_slug(
            thread_slug, current.id, for_update=True
        )
        self.authorize(policy.update(current, record.user_id))
        return ThreadResource.model_validate(
            await action.execute(
                record.id,
                title=request.title,
                body=request.body,
            ),
        )

    async def destroy(
        self,
        thread_slug: str,
        current: FromDishka[User],
        threads: FromDishka[ThreadManager],
        action: FromDishka[DeleteThreadAction],
        policy: FromDishka[ThreadPolicy],
    ) -> None:
        """Delete a thread.

        Args:
            thread_slug: Slug of the thread.
            current: Authenticated user.
            threads: Thread manager.
            action: Action to perform.
            policy: ThreadPolicy used for authorization.
        """
        record = await threads.get_by_slug(
            thread_slug, current.id, for_update=True
        )
        self.authorize(policy.delete(current, record.user_id))
        await action.execute(record.id)
