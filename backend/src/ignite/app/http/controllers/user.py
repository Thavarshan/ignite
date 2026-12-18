"""User controller.

This module implements the user controller.
"""

from dishka import FromDishka

from ignite.app.actions.delete_user import DeleteUserAction
from ignite.app.actions.update_user import UpdateUserAction
from ignite.app.contracts.user_manager import (
    UserManager,
)
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.update_user import UpdateUserRequest
from ignite.app.http.resources.user import UserResource
from ignite.app.http.resources.user_profile import UserProfileResource
from ignite.app.http.resources.users import UsersResource
from ignite.app.models.user import User
from ignite.app.policies import UserPolicy


class UserController(Controller):
    """Handle requests for the authenticated user's own record.

    The requests for the authenticated user's own record is handled.
    """

    async def index(
        self,
        current: FromDishka[User],
        policy: FromDishka[UserPolicy],
    ) -> UsersResource:
        """List the authenticated user.

        Args:
            current: Authenticated user.
            policy: UserPolicy used for authorization.

        Returns:
            The authenticated user.
        """
        self.authorize(policy.view_any(current))
        return UsersResource(
            data=[UserResource.model_validate(current)],
        )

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
