"""Role service.

This module implements the role service.
"""

from collections.abc import Sequence

from ignite.app.cache.invalidation import forget_user_snapshot
from ignite.app.concerns import DispatchesEvents
from ignite.app.contracts.cache import Cache
from ignite.app.contracts.event_dispatcher import EventDispatcher
from ignite.app.contracts.role_manager import RoleManager
from ignite.app.contracts.role_repository import RoleRepository
from ignite.app.contracts.user_repository import UserRepository
from ignite.app.enums.role import Role as RoleName
from ignite.app.events import (
    RoleAssigned,
    RoleCreated,
    RoleDeleted,
    RoleUnassigned,
    RoleUpdated,
)
from ignite.app.exceptions import (
    BuiltInRoleError,
    RoleNotFoundError,
    RoleSlugAlreadyTakenError,
    UserNotFoundError,
)
from ignite.app.models.role import Role
from ignite.app.pagination.page import Page
from ignite.app.support.administrators import ensure_another_administrator
from ignite.app.support.lookup import require_found
from ignite.app.support.slug import unique_slug
from ignite.app.support.sync import changed_ids
from ignite.app.support.transactions import translating_integrity_errors


class RoleService(DispatchesEvents, RoleManager):
    """Business logic for managing roles and their assignments.

    Attributes:
        roles: Role repository.
        users: User repository.
        events: Event dispatcher.
        cache: Cache holding user snapshots, when configured.
    """

    def __init__(
        self,
        roles: RoleRepository,
        users: UserRepository,
        events: EventDispatcher,
        cache: Cache | None = None,
    ) -> None:
        """Store the role and user repositories and dispatcher.

        Args:
            roles: Role repository.
            users: User repository.
            events: Event dispatcher.
            cache: Cache holding user snapshots, when configured.
        """
        self.roles: RoleRepository = roles
        self.users: UserRepository = users
        self.events: EventDispatcher = events
        self.cache: Cache | None = cache

    async def list(self, page: Page | None = None) -> Sequence[Role]:
        """Return the roles, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every role.

        Returns:
            The roles, ordered by identifier.
        """
        return await self.roles.all(page)

    async def get(
        self,
        role_id: int,
        *,
        for_update: bool = False,
    ) -> Role:
        """Return the role with ``role_id``.

        Args:
            role_id: Identifier of the role.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The role with ``role_id``.
        """
        return require_found(
            await self.roles.find(role_id, for_update=for_update),
            lambda: RoleNotFoundError(role_id),
        )

    async def create(
        self,
        *,
        name: str,
        description: str | None = None,
    ) -> Role:
        """Create a role with a slug generated from ``name``.

        Args:
            name: Name of the record.
            description: Description of the role.

        Returns:
            A new role with a generated slug.
        """
        slug = await unique_slug(
            name,
            self.roles.slug_exists,
            fallback="role",
        )
        role = Role(
            name=name,
            slug=slug,
            description=description,
        )
        role = await self._save(role)
        await self.dispatch(
            RoleCreated(
                role_id=role.id,
                name=role.name,
                slug=role.slug,
            ),
        )
        return role

    async def update(
        self,
        role_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Role:
        """Update the role with ``role_id``.

        Renaming a role regenerates its slug while keeping it unique.

        Args:
            role_id: Identifier of the role.
            name: Name of the record.
            description: Description of the role.

        Returns:
            The updated role.
        """
        role = await self.get(role_id)
        if name is not None and name != role.name and RoleName.has(role.slug):
            raise BuiltInRoleError(role.slug)
        if name is not None:
            role.name = name
            role.slug = await unique_slug(
                name,
                self.roles.slug_exists,
                fallback="role",
                current=role.slug,
            )
        if description is not None:
            role.description = description
        role = await self._save(role)
        await self.dispatch(
            RoleUpdated(
                role_id=role.id,
                name=role.name,
                slug=role.slug,
            ),
        )
        return role

    async def delete(self, role_id: int) -> None:
        """Delete the role with ``role_id``.

        Args:
            role_id: Identifier of the role.
        """
        role = await self.get(role_id)
        if RoleName.has(role.slug):
            raise BuiltInRoleError(role.slug)
        await self.roles.delete(role)
        await self.dispatch(
            RoleDeleted(
                role_id=role_id,
                name=role.name,
                slug=role.slug,
            ),
        )

    async def list_for_user(self, user_id: int) -> Sequence[Role]:
        """Return every role assigned to the user with ``user_id``.

        Args:
            user_id: Identifier of the user.

        Returns:
            Every role assigned to the user.
        """
        await self._require_user(user_id)
        return await self.roles.for_user(user_id)

    async def sync_roles(
        self,
        user_id: int,
        role_ids: Sequence[int],
        *,
        actor_user_id: int | None = None,
    ) -> Sequence[Role]:
        """Replace the roles assigned to the user with ``user_id``.

        Duplicate identifiers are assigned once, in order.

        Args:
            user_id: Identifier of the user.
            role_ids: Identifiers of the roles to assign.
            actor_user_id: Identifier of the user making the change.

        Returns:
            Every role assigned to the user afterwards.
        """
        await self._require_user(user_id)
        unique_ids = list(dict.fromkeys(role_ids))
        for role_id in unique_ids:
            await self.get(role_id)
        current = {role.id for role in await self.roles.for_user(user_id)}
        await self._guard_last_admin(user_id, current, set(unique_ids))
        attach, detach = changed_ids(current, unique_ids)
        await self.roles.replace_for_user(user_id, unique_ids)
        await forget_user_snapshot(self.cache, user_id)
        for role_id in attach:
            await self.dispatch(
                RoleAssigned(
                    user_id=user_id,
                    role_id=role_id,
                    actor_user_id=actor_user_id,
                ),
            )
        for role_id in detach:
            await self.dispatch(
                RoleUnassigned(
                    user_id=user_id,
                    role_id=role_id,
                    actor_user_id=actor_user_id,
                ),
            )
        return await self.roles.for_user(user_id)

    async def detach_role(
        self,
        user_id: int,
        role_id: int,
        *,
        actor_user_id: int | None = None,
    ) -> None:
        """Remove the role with ``role_id`` from the user with ``user_id``.

        Detaching a role that is not assigned is a no-op.

        Args:
            user_id: Identifier of the user.
            role_id: Identifier of the role.
            actor_user_id: Identifier of the user making the change.
        """
        await self._require_user(user_id)
        await self.get(role_id)
        assigned = {role.id for role in await self.roles.for_user(user_id)}
        if role_id not in assigned:
            return
        await self._guard_last_admin(user_id, assigned, assigned - {role_id})
        await self.roles.detach_from_user(user_id, role_id)
        await forget_user_snapshot(self.cache, user_id)
        await self.dispatch(
            RoleUnassigned(
                user_id=user_id,
                role_id=role_id,
                actor_user_id=actor_user_id,
            ),
        )

    async def _guard_last_admin(
        self,
        user_id: int,
        current: set[int],
        remaining: set[int],
    ) -> None:
        """Raise when the change would leave no administrator.

        Args:
            user_id: Identifier of the user whose roles change.
            current: Identifiers of the roles the user holds now.
            remaining: Identifiers of the roles the user keeps.
        """
        admin = await self.roles.find_by_slug(RoleName.ADMIN.value)
        if admin is None or admin.id not in current or admin.id in remaining:
            return
        await ensure_another_administrator(self.roles, user_id)

    async def _require_user(self, user_id: int) -> None:
        """Raise when the user with ``user_id`` does not exist."""
        require_found(
            await self.users.find(user_id),
            lambda: UserNotFoundError(user_id),
        )

    async def _save(self, role: Role) -> Role:
        """Save ``role``, mapping a duplicate-slug race to a conflict."""
        async with translating_integrity_errors(
            lambda: RoleSlugAlreadyTakenError(role.slug),
        ):
            return await self.roles.save(role)
