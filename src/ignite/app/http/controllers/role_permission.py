"""Role permission controller.

This module implements the role permission controller.
"""

from dishka import FromDishka

from ignite.app.actions.detach_role_permission import (
    DetachRolePermissionAction,
)
from ignite.app.actions.sync_role_permissions import SyncRolePermissionsAction
from ignite.app.contracts.permission_manager import PermissionManager
from ignite.app.contracts.role_manager import RoleManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.sync_role_permissions import (
    SyncRolePermissionsRequest,
)
from ignite.app.http.resources.permission import PermissionResource
from ignite.app.http.resources.permissions import PermissionsResource
from ignite.app.models.user import User
from ignite.app.policies.role import RolePolicy


class RolePermissionController(Controller):
    """Handle permission grants for a role.

    The permission grants for a role is handled.
    """

    async def index(
        self,
        role_id: int,
        current: FromDishka[User],
        roles: FromDishka[RoleManager],
        permissions: FromDishka[PermissionManager],
        policy: FromDishka[RolePolicy],
    ) -> PermissionsResource:
        """List every permission granted to a role.

        Args:
            role_id: Identifier of the role.
            current: Authenticated user.
            roles: Role manager.
            permissions: Permission manager.
            policy: RolePolicy used for authorization.

        Returns:
            Every permission granted to the role.
        """
        record = await roles.get(role_id)
        self.authorize(policy.view(current, record))
        return PermissionsResource(
            data=[
                PermissionResource.model_validate(permission)
                for permission in await permissions.list_for_role(role_id)
            ],
        )

    async def sync(
        self,
        role_id: int,
        current: FromDishka[User],
        roles: FromDishka[RoleManager],
        request: SyncRolePermissionsRequest,
        action: FromDishka[SyncRolePermissionsAction],
        policy: FromDishka[RolePolicy],
    ) -> PermissionsResource:
        """Replace the permissions granted to a role.

        Args:
            role_id: Identifier of the role.
            current: Authenticated user.
            roles: Role manager.
            request: Incoming HTTP request.
            action: Action to perform.
            policy: RolePolicy used for authorization.

        Returns:
            Every permission granted to the role afterwards.
        """
        record = await roles.get(role_id, for_update=True)
        self.authorize(policy.update(current, record))
        return PermissionsResource(
            data=[
                PermissionResource.model_validate(permission)
                for permission in await action.execute(
                    role_id,
                    request.permission_ids,
                )
            ],
        )

    async def detach(
        self,
        role_id: int,
        permission_id: int,
        current: FromDishka[User],
        roles: FromDishka[RoleManager],
        action: FromDishka[DetachRolePermissionAction],
        policy: FromDishka[RolePolicy],
    ) -> None:
        """Remove one permission grant from a role.

        Args:
            role_id: Identifier of the role.
            permission_id: Identifier of the permission.
            current: Authenticated user.
            roles: Role manager.
            action: Action to perform.
            policy: RolePolicy used for authorization.
        """
        record = await roles.get(role_id, for_update=True)
        self.authorize(policy.update(current, record))
        await action.execute(role_id, permission_id)
