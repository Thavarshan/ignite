"""Permission controller.

This module implements the permission controller.
"""

from typing import Annotated

from dishka import FromDishka
from fastapi import Query

from ignite.app.actions.create_permission import CreatePermissionAction
from ignite.app.actions.delete_permission import DeletePermissionAction
from ignite.app.actions.update_permission import UpdatePermissionAction
from ignite.app.contracts.permission_manager import PermissionManager
from ignite.app.enums.permission_action import PermissionAction
from ignite.app.enums.resource import Resource
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.paginate import PaginateRequest
from ignite.app.http.requests.store_permission import StorePermissionRequest
from ignite.app.http.requests.update_permission import UpdatePermissionRequest
from ignite.app.http.resources.permission import PermissionResource
from ignite.app.http.resources.permission_options import (
    PermissionOptionsResource,
)
from ignite.app.http.resources.permissions import PermissionsResource
from ignite.app.models.user import User
from ignite.app.policies.permission import PermissionPolicy


class PermissionController(Controller):
    """Handle permission requests.

    The permission requests is handled.
    """

    async def index(
        self,
        current: FromDishka[User],
        permissions: FromDishka[PermissionManager],
        page: Annotated[PaginateRequest, Query()],
        policy: FromDishka[PermissionPolicy],
    ) -> PermissionsResource:
        """List one page of permissions.

        Args:
            current: Authenticated user.
            permissions: Permission manager.
            page: Pagination query parameters.
            policy: PermissionPolicy used for authorization.

        Returns:
            The requested page of permissions.
        """
        self.authorize(policy.view_any(current))
        return PermissionsResource(
            data=[
                PermissionResource.model_validate(permission)
                for permission in await permissions.list(page.page())
            ],
        )

    async def options(
        self,
        current: FromDishka[User],
        policy: FromDishka[PermissionPolicy],
    ) -> PermissionOptionsResource:
        """List the resources and actions a permission name can use.

        Args:
            current: Authenticated user.
            policy: PermissionPolicy used for authorization.

        Returns:
            The resources and actions a permission name can be built from.
        """
        self.authorize(policy.view_any(current))
        return PermissionOptionsResource(
            resources=[resource.value for resource in Resource],
            actions=[action.value for action in PermissionAction],
        )

    async def show(
        self,
        permission_id: int,
        current: FromDishka[User],
        permissions: FromDishka[PermissionManager],
        policy: FromDishka[PermissionPolicy],
    ) -> PermissionResource:
        """Show a permission.

        Args:
            permission_id: Identifier of the permission.
            current: Authenticated user.
            permissions: Permission manager.
            policy: PermissionPolicy used for authorization.

        Returns:
            The permission.
        """
        record = await permissions.get(permission_id)
        self.authorize(policy.view(current, record))
        return PermissionResource.model_validate(record)

    async def store(
        self,
        request: StorePermissionRequest,
        current: FromDishka[User],
        action: FromDishka[CreatePermissionAction],
        policy: FromDishka[PermissionPolicy],
    ) -> PermissionResource:
        """Create a permission.

        Args:
            request: Incoming HTTP request.
            current: Authenticated user.
            action: Action to perform.
            policy: PermissionPolicy used for authorization.

        Returns:
            The created permission.
        """
        self.authorize(policy.create(current))
        return PermissionResource.model_validate(
            await action.execute(
                name=request.name,
                description=request.description,
            ),
        )

    async def update(
        self,
        permission_id: int,
        current: FromDishka[User],
        permissions: FromDishka[PermissionManager],
        request: UpdatePermissionRequest,
        action: FromDishka[UpdatePermissionAction],
        policy: FromDishka[PermissionPolicy],
    ) -> PermissionResource:
        """Update a permission.

        Args:
            permission_id: Identifier of the permission.
            current: Authenticated user.
            permissions: Permission manager.
            request: Incoming HTTP request.
            action: Action to perform.
            policy: PermissionPolicy used for authorization.

        Returns:
            The updated permission.
        """
        record = await permissions.get(permission_id, for_update=True)
        self.authorize(policy.update(current, record))
        return PermissionResource.model_validate(
            await action.execute(
                permission_id,
                name=request.name,
                description=request.description,
            ),
        )

    async def destroy(
        self,
        permission_id: int,
        current: FromDishka[User],
        permissions: FromDishka[PermissionManager],
        action: FromDishka[DeletePermissionAction],
        policy: FromDishka[PermissionPolicy],
    ) -> None:
        """Delete a permission.

        Args:
            permission_id: Identifier of the permission.
            current: Authenticated user.
            permissions: Permission manager.
            action: Action to perform.
            policy: PermissionPolicy used for authorization.
        """
        record = await permissions.get(permission_id, for_update=True)
        self.authorize(policy.delete(current, record))
        await action.execute(permission_id)
