"""User controller.

This module implements the user controller.
"""

from typing import Annotated

from dishka import FromDishka
from fastapi import Query

from ignite.app.actions.delete_user import DeleteUserAction
from ignite.app.actions.invite_user import InviteUserAction
from ignite.app.actions.resend_invitation import ResendInvitationAction
from ignite.app.actions.update_user import UpdateUserAction
from ignite.app.contracts.activity_manager import ActivityManager
from ignite.app.contracts.user_manager import (
    UserManager,
)
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.invite_user import InviteUserRequest
from ignite.app.http.requests.paginate import PaginateRequest
from ignite.app.http.requests.update_user import UpdateUserRequest
from ignite.app.http.resources.user import UserResource
from ignite.app.http.resources.user_activity import (
    UserActivityPageResource,
    UserActivityResource,
)
from ignite.app.http.resources.user_profile import UserProfileResource
from ignite.app.http.resources.users import UsersResource
from ignite.app.models.user import User
from ignite.app.policies import UserPolicy
from ignite.app.policies.access import is_admin


class UserController(Controller):
    """Handle requests for the authenticated user's own record.

    The requests for the authenticated user's own record is handled.
    """

    async def index(
        self,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        page: Annotated[PaginateRequest, Query()],
        policy: FromDishka[UserPolicy],
    ) -> UsersResource:
        """List users. Administrators see every account; others see their own.

        Args:
            current: Authenticated user.
            users: User manager.
            page: Pagination query parameters.
            policy: UserPolicy used for authorization.

        Returns:
            One page of users for administrators, or the authenticated user.
        """
        self.authorize(policy.view_any(current))
        if not is_admin(current):
            return UsersResource(
                data=[UserResource.model_validate(current)],
            )
        return UsersResource(
            data=[
                UserResource.model_validate(user)
                for user in await users.list(page.page())
            ],
        )

    async def store(
        self,
        request: InviteUserRequest,
        current: FromDishka[User],
        action: FromDishka[InviteUserAction],
        policy: FromDishka[UserPolicy],
    ) -> UserResource:
        """Add a user with a chosen role and send their invitation.

        Args:
            request: Validated user details and the role to assign.
            current: Authenticated user.
            action: Action to perform.
            policy: UserPolicy used for authorization.

        Returns:
            The new user.
        """
        self.authorize(policy.create(current))
        created = await action.execute(
            name=request.name,
            email=request.email,
            role=request.role,
            actor_user_id=current.id,
        )
        return UserResource.model_validate(created)

    async def resend_invitation(
        self,
        username: str,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        action: FromDishka[ResendInvitationAction],
        policy: FromDishka[UserPolicy],
    ) -> None:
        """Send a fresh invitation to a user who has not set a password.

        Args:
            username: Username of the user.
            current: Authenticated user.
            users: User manager.
            action: Action to perform.
            policy: UserPolicy used for authorization.
        """
        self.authorize(policy.create(current))
        record = await users.get_by_username(username)
        await action.execute(record, actor_user_id=current.id)

    async def show(
        self,
        username: str,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        policy: FromDishka[UserPolicy],
    ) -> UserResource | UserProfileResource:
        """Show a user's record, or only the public profile of others.

        Args:
            username: Username of the user.
            current: Authenticated user.
            users: User manager.
            policy: UserPolicy used for authorization.

        Returns:
            The full record when the caller may view it, otherwise the public
            profile.
        """
        record = await users.get_by_username(username)
        if policy.view(current, record):
            return UserResource.model_validate(record)
        self.authorize(policy.view_profile(current, record))
        return UserProfileResource.model_validate(record)

    async def activity(
        self,
        username: str,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        activities: FromDishka[ActivityManager],
        page: Annotated[PaginateRequest, Query()],
        policy: FromDishka[UserPolicy],
    ) -> UserActivityPageResource:
        """Return an authorized user's activity timeline.

        Args:
            username: Username whose activity is requested.
            current: Authenticated caller.
            users: User manager resolving the profile owner.
            activities: Activity timeline manager.
            page: Pagination query parameters.
            policy: User authorization policy.

        Returns:
            One page of activity and its total count.
        """
        record = await users.get_by_username(username)
        self.authorize(policy.view_activity(current, record))
        return UserActivityPageResource(
            data=[
                UserActivityResource.model_validate(item)
                for item in await activities.list_for_user(
                    record.id,
                    page.page(),
                )
            ],
            total=await activities.count_for_user(record.id),
        )

    async def update(
        self,
        username: str,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        request: UpdateUserRequest,
        action: FromDishka[UpdateUserAction],
        policy: FromDishka[UserPolicy],
    ) -> UserResource:
        """Update the authenticated user.

        Args:
            username: Username of the user.
            current: Authenticated user.
            users: User manager.
            request: Incoming HTTP request.
            action: Action to perform.
            policy: UserPolicy used for authorization.

        Returns:
            The authenticated user.
        """
        record = await users.get_by_username(username, for_update=True)
        user_id = record.id
        self.authorize(policy.update(current, record))
        return UserResource.model_validate(
            await action.execute(
                user_id,
                name=request.name,
                email=request.email,
                password=request.password,
            ),
        )

    async def destroy(
        self,
        username: str,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        action: FromDishka[DeleteUserAction],
        policy: FromDishka[UserPolicy],
    ) -> None:
        """Delete the authenticated user.

        Args:
            username: Username of the user.
            current: Authenticated user.
            users: User manager.
            action: Action to perform.
            policy: UserPolicy used for authorization.
        """
        record = await users.get_by_username(username, for_update=True)
        user_id = record.id
        self.authorize(policy.delete(current, record))
        await action.execute(user_id)
