"""Permission service.

This module implements the permission service.
"""

from collections.abc import Sequence

from ignite.app.cache.invalidation import forget_user_snapshot
from ignite.app.concerns import DispatchesEvents
from ignite.app.contracts.cache import Cache
from ignite.app.contracts.event_dispatcher import EventDispatcher
from ignite.app.contracts.permission_manager import PermissionManager
from ignite.app.contracts.permission_repository import PermissionRepository
from ignite.app.contracts.role_repository import RoleRepository
from ignite.app.contracts.user_repository import UserRepository
from ignite.app.enums.permission_action import PermissionAction
from ignite.app.enums.resource import Resource
from ignite.app.events import (
    PermissionAssigned,
    PermissionCreated,
    PermissionDeleted,
    PermissionUnassigned,
    PermissionUpdated,
)
from ignite.app.exceptions import (
    InvalidPermissionNameError,
    PermissionNameAlreadyTakenError,
    PermissionNotFoundError,
    RoleNotFoundError,
    UserNotFoundError,
)
from ignite.app.models.permission import Permission
from ignite.app.models.role import Role
from ignite.app.pagination.page import Page
from ignite.app.support.lookup import require_found
from ignite.app.support.sync import changed_ids
from ignite.app.support.transactions import translating_integrity_errors


def parse_permission_name(name: str) -> tuple[Resource, str]:
    """Split ``name`` into its resource and action, or raise.

    Only the resources and actions in their enums are allowed, so a name is
    always ``<resource>:<action>`` from a fixed list.
    """
    resource_name, _, action_name = name.partition(":")
    try:
        resource = Resource(resource_name)
        action = PermissionAction(action_name)
    except ValueError as exc:
        raise InvalidPermissionNameError(name) from exc
    return resource, action.value


class PermissionService(DispatchesEvents, PermissionManager):
    """Business logic for managing permissions and their grants.

    Attributes:
        permissions: Permission repository.
        roles: Role repository.
        users: User repository.
        events: Event dispatcher.
    """

    def __init__(
        self,
        permissions: PermissionRepository,
        roles: RoleRepository,
        users: UserRepository,
        events: EventDispatcher,
        cache: Cache | None = None,
    ) -> None:
        """Store the repositories, event dispatcher and user snapshot cache.

        Args:
            permissions: Permission repository.
            roles: Role repository.
            users: User repository.
            events: Event dispatcher.
            cache: Cache holding user snapshots, when configured.
        """
        self.permissions: PermissionRepository = permissions
        self.roles: RoleRepository = roles
        self.users: UserRepository = users
        self.events: EventDispatcher = events
        self.cache: Cache | None = cache

    async def list(self, page: Page | None = None) -> Sequence[Permission]:
        """Return the permissions, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every permission.

        Returns:
            The permissions, ordered by identifier.
        """
        return await self.permissions.all(page)

    async def first(self) -> Permission:
        """Return the first permission, raising when none exist.

        Returns:
            The first permission, raising when none exist.
        """
        return require_found(
            await self.permissions.first(),
            PermissionNotFoundError,
        )

    async def get(
        self,
        permission_id: int,
        *,
        for_update: bool = False,
    ) -> Permission:
        """Return the permission with ``permission_id``.

        Args:
            permission_id: Identifier of the permission.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The permission with ``permission_id``.
        """
        return require_found(
            await self.permissions.find(permission_id, for_update=for_update),
            lambda: PermissionNotFoundError(permission_id),
        )

    async def create(
        self,
        *,
        name: str,
        description: str | None = None,
    ) -> Permission:
        """Create a permission deriving resource and action from ``name``.

        Args:
            name: Full permission name, such as ``users:read``.
            description: Description of the permission.

        Returns:
            A new permission with its resource and action derived.
        """
        resource, action = parse_permission_name(name)
        if await self.permissions.name_exists(name):
            raise PermissionNameAlreadyTakenError(name)
        permission = Permission(
            name=name,
            resource=resource,
            action=action,
            description=description,
        )
        permission = await self._save(permission)
        await self.dispatch(
            PermissionCreated(
                permission_id=permission.id,
                name=permission.name,
                resource=permission.resource,
                action=permission.action,
            ),
        )
        return permission

    async def update(
        self,
        permission_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Permission:
        """Update the permission with ``permission_id``.

        Renaming a permission re-derives its resource and action.

        Args:
            permission_id: Identifier of the permission.
            name: Full permission name, such as ``users:read``.
            description: Description of the permission.

        Returns:
            The updated permission.
        """
        permission = await self.get(permission_id)
        if name is not None and name != permission.name:
            resource, action = parse_permission_name(name)
            if await self.permissions.name_exists(name):
                raise PermissionNameAlreadyTakenError(name)
            permission.name = name
            permission.resource = resource
            permission.action = action
        if description is not None:
            permission.description = description
        permission = await self._save(permission)
        await self.dispatch(
            PermissionUpdated(
                permission_id=permission.id,
                name=permission.name,
                resource=permission.resource,
                action=permission.action,
            ),
        )
        return permission

    async def delete(self, permission_id: int) -> None:
        """Delete the permission with ``permission_id``.

        Args:
            permission_id: Identifier of the permission.
        """
        permission = await self.get(permission_id)
        holders = await self.permissions.user_ids_for_permission(permission_id)
        await self.permissions.delete(permission)
        await self._evict(holders)
        await self.dispatch(
            PermissionDeleted(
                permission_id=permission_id,
                name=permission.name,
                resource=permission.resource,
                action=permission.action,
            ),
        )

    async def list_for_role(self, role_id: int) -> Sequence[Permission]:
        """Return every permission granted to the role with ``role_id``.

        Args:
            role_id: Identifier of the role.

        Returns:
            Every permission granted to the role.
        """
        await self._require_role(role_id)
        return await self.permissions.for_role(role_id)

    async def sync_permissions(
        self,
        role_id: int,
        permission_ids: Sequence[int],
    ) -> Sequence[Permission]:
        """Replace the permissions granted to the role with ``role_id``.

        Duplicate identifiers are granted once, in order.

        Args:
            role_id: Identifier of the role.
            permission_ids: Identifiers of the permissions to grant.

        Returns:
            Every permission granted to the role afterwards.
        """
        role = await self._require_role(role_id)
        unique_ids = list(dict.fromkeys(permission_ids))
        for permission_id in unique_ids:
            await self.get(permission_id)
        current = {
            permission.id
            for permission in await self.permissions.for_role(role_id)
        }
        attach, detach = changed_ids(current, unique_ids)
        await self.permissions.replace_for_role(role_id, unique_ids)
        await self._evict(await self.roles.user_ids_for_slug(role.slug))
        for permission_id in attach:
            await self.dispatch(
                PermissionAssigned(
                    role_id=role_id, permission_id=permission_id
                ),
            )
        for permission_id in detach:
            await self.dispatch(
                PermissionUnassigned(
                    role_id=role_id, permission_id=permission_id
                ),
            )
        return await self.permissions.for_role(role_id)

    async def detach_permission(
        self,
        role_id: int,
        permission_id: int,
    ) -> None:
        """Remove the permission with ``permission_id`` from the role.

        Detaching a permission that is not granted is a no-op.

        Args:
            role_id: Identifier of the role.
            permission_id: Identifier of the permission.
        """
        role = await self._require_role(role_id)
        await self.get(permission_id)
        granted = {
            permission.id
            for permission in await self.permissions.for_role(role_id)
        }
        if permission_id not in granted:
            return
        await self.permissions.detach_from_role(role_id, permission_id)
        await self._evict(await self.roles.user_ids_for_slug(role.slug))
        await self.dispatch(
            PermissionUnassigned(
                role_id=role_id,
                permission_id=permission_id,
            ),
        )

    async def list_for_user(self, user_id: int) -> Sequence[Permission]:
        """Return every permission granted through the user's roles.

        Args:
            user_id: Identifier of the user.

        Returns:
            Every permission granted to the user, without duplicates.
        """
        await self._require_user(user_id)
        return await self.permissions.for_user(user_id)

    async def _require_role(self, role_id: int) -> Role:
        """Return the role with ``role_id``, raising when it does not exist."""
        return require_found(
            await self.roles.find(role_id),
            lambda: RoleNotFoundError(role_id),
        )

    async def _evict(self, user_ids: Sequence[int]) -> None:
        """Evict the cached access data of each user in ``user_ids``."""
        for user_id in user_ids:
            await forget_user_snapshot(self.cache, user_id)

    async def _require_user(self, user_id: int) -> None:
        """Raise when the user with ``user_id`` does not exist."""
        require_found(
            await self.users.find(user_id),
            lambda: UserNotFoundError(user_id),
        )

    async def _save(self, permission: Permission) -> Permission:
        """Save ``permission``, mapping a duplicate-name race to a conflict."""
        async with translating_integrity_errors(
            lambda: PermissionNameAlreadyTakenError(permission.name),
        ):
            return await self.permissions.save(permission)
