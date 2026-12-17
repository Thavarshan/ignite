"""Channel controller.

This module implements the channel controller.
"""

from typing import Annotated

from dishka import FromDishka
from fastapi import Query

from ignite.app.actions.create_channel import CreateChannelAction
from ignite.app.actions.delete_channel import DeleteChannelAction
from ignite.app.actions.update_channel import UpdateChannelAction
from ignite.app.contracts.channel_manager import ChannelManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.paginate import PaginateRequest
from ignite.app.http.requests.store_channel import StoreChannelRequest
from ignite.app.http.requests.update_channel import UpdateChannelRequest
from ignite.app.http.resources.channel import ChannelResource
from ignite.app.http.resources.channels import ChannelsResource
from ignite.app.models.user import User
from ignite.app.policies.channel import ChannelPolicy


class ChannelController(Controller):
    """Handle forum channel requests.

    The forum channel requests is handled.
    """

    async def index(
        self,
        current: FromDishka[User],
        channels: FromDishka[ChannelManager],
        page: Annotated[PaginateRequest, Query()],
        policy: FromDishka[ChannelPolicy],
    ) -> ChannelsResource:
        """List one page of channels.

        Args:
            current: Authenticated user.
            channels: Channel manager.
            page: Pagination query parameters.
            policy: ChannelPolicy used for authorization.

        Returns:
            The requested page of channels.
        """
        self.authorize(policy.view_any(current))
        return ChannelsResource(
            data=[
                ChannelResource.model_validate(channel)
                for channel in await channels.list(page.page())
            ],
        )

    async def show(
        self,
        channel_slug: str,
        current: FromDishka[User],
        channels: FromDishka[ChannelManager],
        policy: FromDishka[ChannelPolicy],
    ) -> ChannelResource:
        """Show a channel.

        Args:
            channel_slug: Slug of the channel.
            current: Authenticated user.
            channels: Channel manager.
            policy: ChannelPolicy used for authorization.

        Returns:
            The channel.
        """
        record = await channels.get_by_slug(channel_slug)
        self.authorize(policy.view(current, record))
        return ChannelResource.model_validate(record)

    async def store(
        self,
        request: StoreChannelRequest,
        current: FromDishka[User],
        action: FromDishka[CreateChannelAction],
        policy: FromDishka[ChannelPolicy],
    ) -> ChannelResource:
        """Create a channel.

        Args:
            request: Incoming HTTP request.
            current: Authenticated user.
            action: Action to perform.
            policy: ChannelPolicy used for authorization.

        Returns:
            The created channel.
        """
        self.authorize(policy.create(current))
        return ChannelResource.model_validate(
            await action.execute(
                name=request.name,
                description=request.description,
                user_id=current.id,
            ),
        )

    async def update(
        self,
        channel_slug: str,
        current: FromDishka[User],
        channels: FromDishka[ChannelManager],
        request: UpdateChannelRequest,
        action: FromDishka[UpdateChannelAction],
        policy: FromDishka[ChannelPolicy],
    ) -> ChannelResource:
        """Update a channel.

        Args:
            channel_slug: Slug of the channel.
            current: Authenticated user.
            channels: Channel manager.
            request: Incoming HTTP request.
            action: Action to perform.
            policy: ChannelPolicy used for authorization.

        Returns:
            The updated channel.
        """
        record = await channels.get_by_slug(channel_slug, for_update=True)
        self.authorize(policy.update(current, record))
        return ChannelResource.model_validate(
            await action.execute(
                record.id,
                name=request.name,
                description=request.description,
            ),
        )

    async def destroy(
        self,
        channel_slug: str,
        current: FromDishka[User],
        channels: FromDishka[ChannelManager],
        action: FromDishka[DeleteChannelAction],
        policy: FromDishka[ChannelPolicy],
    ) -> None:
        """Delete a channel.

        Args:
            channel_slug: Slug of the channel.
            current: Authenticated user.
            channels: Channel manager.
            action: Action to perform.
            policy: ChannelPolicy used for authorization.
        """
        record = await channels.get_by_slug(channel_slug, for_update=True)
        self.authorize(policy.delete(current, record))
        await action.execute(record.id)
