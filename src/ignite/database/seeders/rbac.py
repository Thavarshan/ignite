"""RBAC seeder.

This module implements seeding the default roles, the permission
catalog, their grants, and the default administrator account.
"""

from ignite.app.contracts.permission_manager import PermissionManager
from ignite.app.contracts.role_manager import RoleManager
from ignite.app.contracts.user_manager import UserManager
from ignite.app.contracts.user_repository import UserRepository
from ignite.app.enums.permission_action import PermissionAction
from ignite.app.enums.resource import Resource
from ignite.app.enums.role import Role as RoleName
from ignite.app.models.role import Role
from ignite.app.models.user import User
from ignite.app.policies.access import permission_name_for
from ignite.app.support.permission_catalog import permission_description_for
from ignite.app.support.repository import Config
from ignite.database.seeders.seeder import Seeder

_LEGACY_DEFAULT_DESCRIPTIONS = {
    Resource.KNOWLEDGE_BASES: "Manage application knowledge base metadata.",
    Resource.KNOWLEDGE_SOURCES: "Manage approved knowledge sources.",
}

USER_PERMISSIONS = (
    (Resource.USERS, PermissionAction.READ),
    (Resource.USERS, PermissionAction.UPDATE),
    (Resource.USERS, PermissionAction.DELETE),
    (Resource.ROLES, PermissionAction.READ),
    (Resource.PERMISSIONS, PermissionAction.READ),
    (Resource.CHANNELS, PermissionAction.READ),
    (Resource.THREADS, PermissionAction.READ),
    (Resource.THREADS, PermissionAction.CREATE),
    (Resource.THREADS, PermissionAction.UPDATE),
    (Resource.THREADS, PermissionAction.DELETE),
    (Resource.REPLIES, PermissionAction.READ),
    (Resource.REPLIES, PermissionAction.CREATE),
    (Resource.REPLIES, PermissionAction.UPDATE),
    (Resource.REPLIES, PermissionAction.DELETE),
    (Resource.WORKFLOWS, PermissionAction.READ),
    (Resource.WORKFLOWS, PermissionAction.CREATE),
    (Resource.TICKETS, PermissionAction.READ),
    (Resource.TICKETS, PermissionAction.CREATE),
)

AGENT_PERMISSIONS = (
    (Resource.USERS, PermissionAction.READ),
    (Resource.ROLES, PermissionAction.READ),
    (Resource.PERMISSIONS, PermissionAction.READ),
    (Resource.CHANNELS, PermissionAction.READ),
    (Resource.THREADS, PermissionAction.READ),
    (Resource.THREADS, PermissionAction.CREATE),
    (Resource.REPLIES, PermissionAction.READ),
    (Resource.REPLIES, PermissionAction.CREATE),
    (Resource.WORKFLOWS, PermissionAction.READ),
    (Resource.WORKFLOWS, PermissionAction.CREATE),
    (Resource.TICKETS, PermissionAction.READ),
    (Resource.TICKETS, PermissionAction.UPDATE),
    (Resource.TICKET_NOTES, PermissionAction.READ),
    (Resource.TICKET_NOTES, PermissionAction.CREATE),
    (Resource.KNOWLEDGE_BASES, PermissionAction.READ),
    (Resource.KNOWLEDGE_SOURCES, PermissionAction.READ),
)


class RbacSeeder(Seeder):
    """Seed default RBAC roles, permissions, grants and an admin.

    Attributes:
        config: Application configuration.
        users: User repository.
        user_manager: User manager service.
        role_manager: Role manager service.
        permission_manager: Permission manager service.
    """

    def __init__(
        self,
        config: Config,
        users: UserRepository,
        user_manager: UserManager,
        role_manager: RoleManager,
        permission_manager: PermissionManager,
    ) -> None:
        """Store the configuration, hasher, repositories and managers.

        Args:
            config: Application configuration.
            users: User repository.
            user_manager: User manager service.
            role_manager: Role manager service.
            permission_manager: Permission manager service.
        """
        self.config = config
        self.users = users
        self.user_manager = user_manager
        self.role_manager = role_manager
        self.permission_manager = permission_manager

    async def run(self) -> None:
        """Seed the RBAC catalog and admin account idempotently.

        Existing records are reused: roles and permissions are
        matched by slug and name, grants are synced, and the
        administrator is created only when missing.
        """
        permissions = await self._seed_permissions()
        admin_role = await self._role(RoleName.ADMIN)
        agent_role = await self._role(RoleName.AGENT)
        user_role = await self._role(RoleName.USER)
        await self.permission_manager.sync_permissions(
            admin_role.id,
            list(permissions.values()),
        )
        await self.permission_manager.sync_permissions(
            agent_role.id,
            [
                permissions[permission_name_for(resource, action)]
                for resource, action in AGENT_PERMISSIONS
            ],
        )
        await self.permission_manager.sync_permissions(
            user_role.id,
            [
                permissions[permission_name_for(resource, action)]
                for resource, action in USER_PERMISSIONS
            ],
        )
        admin = await self._admin()
        await self.role_manager.sync_roles(admin.id, [admin_role.id])

    async def _seed_permissions(self) -> dict[str, int]:
        """Create or normalize every catalog permission."""
        existing = {
            permission.name: permission
            for permission in await self.permission_manager.list()
        }
        seeded: dict[str, int] = {}
        for resource in Resource:
            for action in PermissionAction:
                name = permission_name_for(resource, action)
                description = permission_description_for(resource, action)
                permission = existing.get(name)
                if permission is not None:
                    if not permission.description or (
                        permission.description
                        == _LEGACY_DEFAULT_DESCRIPTIONS.get(resource)
                    ):
                        permission = await self.permission_manager.update(
                            permission.id,
                            description=description,
                        )
                    seeded[name] = permission.id
                    continue
                permission = await self.permission_manager.create(
                    name=name,
                    description=description,
                )
                seeded[name] = permission.id
        return seeded

    async def _role(self, role: RoleName) -> Role:
        """Return the role for ``role``, creating it when missing."""
        for existing in await self.role_manager.list():
            if existing.slug == role.value:
                return existing
        return await self.role_manager.create(name=role.value.capitalize())

    async def _admin(self) -> User:
        """Return the default administrator, creating it when missing."""
        email = self.config.require_str("auth.admin.email")
        existing = await self.users.find_by_email(email)
        if existing is not None:
            return existing
        return await self.user_manager.create(
            name=self.config.require_str("auth.admin.name"),
            email=email,
            password=self._admin_password(),
        )

    def _admin_password(self) -> str:
        """Return the administrator password, requiring one outside local.

        Raises:
            RuntimeError: When no password is configured outside the
                ``local`` environment.
        """
        password = self.config.require_str("auth.admin.password")
        if password:
            return password
        if self.config.require_str("app.env") == "local":
            return self.config.get_str("auth.admin.local_password")
        message = "ADMIN_PASSWORD must be set outside the local environment."
        raise RuntimeError(message)
