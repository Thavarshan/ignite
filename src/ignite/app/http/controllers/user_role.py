"""User role controller.

This module implements the user role controller.
"""

from dishka import FromDishka

from ignite.app.actions.detach_user_role import DetachUserRoleAction
from ignite.app.actions.sync_user_roles import SyncUserRolesAction
from ignite.app.contracts.role_manager import RoleManager
from ignite.app.contracts.user_manager import UserManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.sync_user_roles import SyncUserRolesRequest
from ignite.app.http.resources.role import RoleResource
from ignite.app.http.resources.roles import RolesResource
from ignite.app.models.user import User
from ignite.app.policies import UserPolicy


class UserRoleController(Controller):
    """Handle role assignments for a user.

    The role assignments for a user is handled.
    """

    async def index(
        self,
        username: str,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        roles: FromDishka[RoleManager],
        policy: FromDishka[UserPolicy],
    ) -> RolesResource:
        """List every role assigned to a user.

        Args:
            username: Username of the user.
            current: Authenticated user.
            users: User manager.
            roles: Role manager.
            policy: UserPolicy used for authorization.

        Returns:
            Every role assigned to the user.
        """
        record = await users.get_by_username(username)
        user_id = record.id
        self.authorize(policy.view(current, record))
        return RolesResource(
            data=[
                RoleResource.model_validate(role)
                for role in await roles.list_for_user(user_id)
            ],
        )

    async def sync(
        self,
        username: str,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        request: SyncUserRolesRequest,
        action: FromDishka[SyncUserRolesAction],
        policy: FromDishka[UserPolicy],
    ) -> RolesResource:
        """Replace the roles assigned to a user.

        Args:
            username: Username of the user.
            current: Authenticated user.
            users: User manager.
            request: Incoming HTTP request.
            action: Action to perform.
            policy: UserPolicy used for authorization.

        Returns:
            Every role assigned to the user afterwards.
        """
        record = await users.get_by_username(username, for_update=True)
        user_id = record.id
        self.authorize(policy.manage_roles(current, record))
        return RolesResource(
            data=[
                RoleResource.model_validate(role)
                for role in await action.execute(
                    user_id,
                    request.role_ids,
                    actor_user_id=current.id,
                )
            ],
        )

    async def detach(
        self,
        username: str,
        role_id: int,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        action: FromDishka[DetachUserRoleAction],
        policy: FromDishka[UserPolicy],
    ) -> None:
        """Remove one role assignment from a user.

        Args:
            username: Username of the user.
            role_id: Identifier of the role.
            current: Authenticated user.
            users: User manager.
            action: Action to perform.
            policy: UserPolicy used for authorization.
        """
        record = await users.get_by_username(username, for_update=True)
        user_id = record.id
        self.authorize(policy.manage_roles(current, record))
        await action.execute(
            user_id,
            role_id,
            actor_user_id=current.id,
        )
