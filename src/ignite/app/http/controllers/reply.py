"""Reply controller.

This module implements the reply controller.
"""

from typing import Annotated

from dishka import FromDishka
from fastapi import Query

from ignite.app.actions.create_reply import CreateReplyAction
from ignite.app.actions.delete_reply import DeleteReplyAction
from ignite.app.actions.update_reply import UpdateReplyAction
from ignite.app.contracts.reply_manager import ReplyManager
from ignite.app.contracts.thread_manager import ThreadManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.paginate import PaginateRequest
from ignite.app.http.requests.store_reply import StoreReplyRequest
from ignite.app.http.requests.update_reply import UpdateReplyRequest
from ignite.app.http.resources.replies import RepliesResource
from ignite.app.http.resources.reply import ReplyResource
from ignite.app.models.user import User
from ignite.app.policies.reply import ReplyPolicy


class ReplyController(Controller):
    """Handle forum reply requests.

    The forum reply requests is handled.
    """

    async def index(
        self,
        thread_slug: str,
        current: FromDishka[User],
        threads: FromDishka[ThreadManager],
        replies: FromDishka[ReplyManager],
        page: Annotated[PaginateRequest, Query()],
        policy: FromDishka[ReplyPolicy],
    ) -> RepliesResource:
        """List one page of the replies in a thread.

        Args:
            thread_slug: Slug of the thread.
            current: Authenticated user.
            threads: Thread manager.
            replies: Reply manager.
            page: Pagination query parameters.
            policy: ReplyPolicy used for authorization.

        Returns:
            The requested page of replies.
        """
        self.authorize(policy.view_any(current))
        thread = await threads.get_by_slug(thread_slug, current.id)
        return RepliesResource(
            data=[
                ReplyResource.model_validate(reply)
                for reply in await replies.list(
                    thread.id, current.id, page.page()
                )
            ],
        )

    async def show(
        self,
        reply_id: int,
        current: FromDishka[User],
        replies: FromDishka[ReplyManager],
        policy: FromDishka[ReplyPolicy],
    ) -> ReplyResource:
        """Show a reply.

        Args:
            reply_id: Identifier of the reply.
            current: Authenticated user.
            replies: Reply manager.
            policy: ReplyPolicy used for authorization.

        Returns:
            The reply.
        """
        record = await replies.get(reply_id, current.id)
        self.authorize(policy.view(current, record))
        return ReplyResource.model_validate(record)

    async def store(
        self,
        thread_slug: str,
        request: StoreReplyRequest,
        current: FromDishka[User],
        threads: FromDishka[ThreadManager],
        action: FromDishka[CreateReplyAction],
        policy: FromDishka[ReplyPolicy],
    ) -> ReplyResource:
        """Create a reply in a thread.

        Args:
            thread_slug: Slug of the thread.
            request: Incoming HTTP request.
            current: Authenticated user.
            threads: Thread manager.
            action: Action to perform.
            policy: ReplyPolicy used for authorization.

        Returns:
            The created reply.
        """
        self.authorize(policy.create(current))
        thread = await threads.get_by_slug(thread_slug, current.id)
        return ReplyResource.model_validate(
            await action.execute(
                thread_id=thread.id,
                user_id=current.id,
                body=request.body,
            ),
        )

    async def update(
        self,
        reply_id: int,
        current: FromDishka[User],
        replies: FromDishka[ReplyManager],
        request: UpdateReplyRequest,
        action: FromDishka[UpdateReplyAction],
        policy: FromDishka[ReplyPolicy],
    ) -> ReplyResource:
        """Update a reply.

        Args:
            reply_id: Identifier of the reply.
            current: Authenticated user.
            replies: Reply manager.
            request: Incoming HTTP request.
            action: Action to perform.
            policy: ReplyPolicy used for authorization.

        Returns:
            The updated reply.
        """
        record = await replies.get(reply_id, current.id, for_update=True)
        self.authorize(policy.update(current, record.user_id))
        return ReplyResource.model_validate(
            await action.execute(
                reply_id,
                body=request.body,
            ),
        )

    async def destroy(
        self,
        reply_id: int,
        current: FromDishka[User],
        replies: FromDishka[ReplyManager],
        action: FromDishka[DeleteReplyAction],
        policy: FromDishka[ReplyPolicy],
    ) -> None:
        """Delete a reply.

        Args:
            reply_id: Identifier of the reply.
            current: Authenticated user.
            replies: Reply manager.
            action: Action to perform.
            policy: ReplyPolicy used for authorization.
        """
        record = await replies.get(reply_id, current.id, for_update=True)
        self.authorize(policy.delete(current, record.user_id))
        await action.execute(reply_id)
