"""User permission controller.

This module implements the user permission controller.
"""

from dishka import FromDishka

from ignite.app.contracts.permission_manager import PermissionManager
from ignite.app.contracts.user_manager import UserManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.resources.permission import PermissionResource
from ignite.app.http.resources.permissions import PermissionsResource
from ignite.app.models.user import User
from ignite.app.policies import UserPolicy


class UserPermissionController(Controller):
    """Handle the permissions a user holds through roles.

    The permissions a user holds through roles is handled.
    """

    async def index(
        self,
        username: str,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        permissions: FromDishka[PermissionManager],
        policy: FromDishka[UserPolicy],
    ) -> PermissionsResource:
        """List every permission granted through a user's roles.

        Args:
            username: Username of the user.
            current: Authenticated user.
            users: User manager.
            permissions: Permission manager.
            policy: UserPolicy used for authorization.

        Returns:
            Every permission granted to the user, without duplicates.
        """
        record = await users.get_by_username(username)
        user_id = record.id
        self.authorize(policy.view(current, record))
        return PermissionsResource(
            data=[
                PermissionResource.model_validate(permission)
                for permission in await permissions.list_for_user(user_id)
            ],
        )
