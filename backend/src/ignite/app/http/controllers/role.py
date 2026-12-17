"""Role controller.

This module implements the role controller.
"""

from typing import Annotated

from dishka import FromDishka
from fastapi import Query

from ignite.app.actions.create_role import CreateRoleAction
from ignite.app.actions.delete_role import DeleteRoleAction
from ignite.app.actions.update_role import UpdateRoleAction
from ignite.app.contracts.role_manager import RoleManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.paginate import PaginateRequest
from ignite.app.http.requests.store_role import StoreRoleRequest
from ignite.app.http.requests.update_role import UpdateRoleRequest
from ignite.app.http.resources.role import RoleResource
from ignite.app.http.resources.roles import RolesResource
from ignite.app.models.user import User
from ignite.app.policies.role import RolePolicy


class RoleController(Controller):
    """Handle role requests.

    The role requests is handled.
    """

    async def index(
        self,
        current: FromDishka[User],
        roles: FromDishka[RoleManager],
        page: Annotated[PaginateRequest, Query()],
        policy: FromDishka[RolePolicy],
    ) -> RolesResource:
        """List one page of roles.

        Args:
            current: Authenticated user.
            roles: Role manager.
            page: Pagination query parameters.
            policy: RolePolicy used for authorization.

        Returns:
            The requested page of roles.
        """
        self.authorize(policy.view_any(current))
        return RolesResource(
            data=[
                RoleResource.model_validate(role)
                for role in await roles.list(page.page())
            ],
        )

    async def show(
        self,
        role_id: int,
        current: FromDishka[User],
        roles: FromDishka[RoleManager],
        policy: FromDishka[RolePolicy],
    ) -> RoleResource:
        """Show a role.

        Args:
            role_id: Identifier of the role.
            current: Authenticated user.
            roles: Role manager.
            policy: RolePolicy used for authorization.

        Returns:
            The role.
        """
        record = await roles.get(role_id)
        self.authorize(policy.view(current, record))
        return RoleResource.model_validate(record)

    async def store(
        self,
        request: StoreRoleRequest,
        current: FromDishka[User],
        action: FromDishka[CreateRoleAction],
        policy: FromDishka[RolePolicy],
    ) -> RoleResource:
        """Create a role.

        Args:
            request: Incoming HTTP request.
            current: Authenticated user.
            action: Action to perform.
            policy: RolePolicy used for authorization.

        Returns:
            The created role.
        """
        self.authorize(policy.create(current))
        return RoleResource.model_validate(
            await action.execute(
                name=request.name,
                description=request.description,
            ),
        )

    async def update(
        self,
        role_id: int,
        current: FromDishka[User],
        roles: FromDishka[RoleManager],
        request: UpdateRoleRequest,
        action: FromDishka[UpdateRoleAction],
        policy: FromDishka[RolePolicy],
    ) -> RoleResource:
        """Update a role.

        Args:
            role_id: Identifier of the role.
            current: Authenticated user.
            roles: Role manager.
            request: Incoming HTTP request.
            action: Action to perform.
            policy: RolePolicy used for authorization.

        Returns:
            The updated role.
        """
        record = await roles.get(role_id, for_update=True)
        self.authorize(policy.update(current, record))
        return RoleResource.model_validate(
            await action.execute(
                role_id,
                name=request.name,
                description=request.description,
            ),
        )

    async def destroy(
        self,
        role_id: int,
        current: FromDishka[User],
        roles: FromDishka[RoleManager],
        action: FromDishka[DeleteRoleAction],
        policy: FromDishka[RolePolicy],
    ) -> None:
        """Delete a role.

        Args:
            role_id: Identifier of the role.
            current: Authenticated user.
            roles: Role manager.
            action: Action to perform.
            policy: RolePolicy used for authorization.
        """
        record = await roles.get(role_id, for_update=True)
        self.authorize(policy.delete(current, record))
        await action.execute(role_id)
