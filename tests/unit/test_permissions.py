"""Tests for permissions, the resource enum and RBAC assignments."""

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.actions.create_permission import CreatePermissionAction
from ignite.app.actions.delete_permission import DeletePermissionAction
from ignite.app.actions.detach_role_permission import (
    DetachRolePermissionAction,
)
from ignite.app.actions.sync_role_permissions import SyncRolePermissionsAction
from ignite.app.actions.update_permission import UpdatePermissionAction
from ignite.app.cache.drivers import MemoryCache
from ignite.app.cache.keys import user_cache_key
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
from ignite.app.http.controllers.permission import PermissionController
from ignite.app.http.requests.store_permission import StorePermissionRequest
from ignite.app.http.requests.sync_role_permissions import (
    SyncRolePermissionsRequest,
)
from ignite.app.http.requests.update_permission import UpdatePermissionRequest
from ignite.app.http.resources.permission import PermissionResource
from ignite.app.http.resources.permissions import PermissionsResource
from ignite.app.models.permission import Permission
from ignite.app.models.role import Role
from ignite.app.models.user import User
from ignite.app.policies.access import (
    attach_permissions,
    has_permission,
    is_admin,
    permission_name_for,
    permission_names,
    role_slugs,
)
from ignite.app.policies.permission import PermissionPolicy
from ignite.app.repositories.permission import SqlPermissionRepository
from ignite.app.repositories.user import SqlUserRepository
from ignite.app.services.permission import parse_permission_name
from ignite.app.support.permission_catalog import permission_description_for
from ignite.app.support.repository import Config
from ignite.database.factories.permission import PermissionFactory
from ignite.database.seeders.rbac import (
    AGENT_PERMISSIONS,
    USER_PERMISSIONS,
    RbacSeeder,
)
from tests.unit.fakes import (
    RecordingDispatcher,
    build_permission_service,
    build_role_service,
    build_user,
    build_user_service,
)


async def create_user(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> User:
    """Persist a user to grant permissions through roles."""
    users = build_user_service(session, dispatcher)
    return await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )


def test_resource_enum_values() -> None:
    """Expose every resource a permission can target."""
    assert [item.value for item in Resource] == [
        "users",
        "roles",
        "permissions",
        "channels",
        "threads",
        "replies",
        "workflows",
        "tickets",
        "ticket_notes",
        "knowledge_bases",
        "knowledge_sources",
    ]
    assert Resource.USERS.value == "users"
    assert Resource("channels") is Resource.CHANNELS


def test_permission_exceptions() -> None:
    """Expose permission identifiers and naming conflicts."""
    missing = PermissionNotFoundError(7)
    taken = PermissionNameAlreadyTakenError("users:read")
    invalid = InvalidPermissionNameError("usersread")

    assert missing.permission_id == 7
    assert str(missing) == "Permission 7 not found."
    assert str(PermissionNotFoundError()) == "Permission not found."
    assert taken.name == "users:read"
    assert taken.status_code == 422
    assert taken.code == "permission_name_already_taken"
    assert invalid.name == "usersread"
    assert invalid.status_code == 422
    assert invalid.code == "invalid_permission_name"


def test_permission_policy_allows_holders_and_admins() -> None:
    """Allow shared permission data to holders and administrators."""
    owner = build_user(user_id=1)
    other = build_user(user_id=2, email="grace@example.com")
    attach_permissions(
        owner,
        roles=["user"],
        permissions=[
            "permissions:read",
            "permissions:create",
            "permissions:update",
            "permissions:delete",
        ],
    )
    attach_permissions(other, roles=["admin"], permissions=[])
    permission = Permission(
        name="users:read",
        resource=Resource.USERS,
        action="read",
    )

    assert PermissionPolicy().view(other, permission)
    assert PermissionPolicy().create(other)
    assert PermissionPolicy().update(other, permission)
    assert PermissionPolicy().delete(other, permission)
    assert PermissionPolicy().view(owner, permission)


def test_permission_requests_never_accept_resource_separately() -> None:
    """Derive resource and action in the service, never from payloads."""
    assert "resource" not in StorePermissionRequest.model_fields
    assert "action" not in StorePermissionRequest.model_fields
    assert "resource" not in UpdatePermissionRequest.model_fields
    assert "action" not in UpdatePermissionRequest.model_fields

    with pytest.raises(ValidationError):
        StorePermissionRequest.model_validate(
            {"name": "users:read", "resource": "users"},
        )
    with pytest.raises(ValidationError):
        UpdatePermissionRequest.model_validate({"action": "read"})


def test_sync_permissions_request_defaults_to_no_grants() -> None:
    """Syncing without identifiers clears the grants."""
    assert SyncRolePermissionsRequest.model_validate({}).permission_ids == []
    assert SyncRolePermissionsRequest.model_validate(
        {"permission_ids": [1, 1, 2]},
    ).permission_ids == [1, 1, 2]


async def test_permission_resource_serialises_a_permission(
    session: AsyncSession,
) -> None:
    """Build permission resources from permission records."""
    service = build_permission_service(session)
    permission = await service.create(
        name="users:read",
        description="Can read users",
    )

    single = PermissionResource.model_validate(permission)
    collection = PermissionsResource(data=[single])

    assert single.name == "users:read"
    assert single.resource == Resource.USERS
    assert single.action == "read"
    assert single.model_dump()["resource"] == "users"
    assert collection.data[0].id == permission.id


async def test_permission_service_crud(
    session: AsyncSession,
) -> None:
    """Create, list, update and delete permissions from their names."""
    service = build_permission_service(session)
    permissions = SqlPermissionRepository(session)

    assert list(await service.list()) == []

    users_read = await service.create(
        name="users:read",
        description="Can read users",
    )
    channels_update = await service.create(name="channels:update")

    assert users_read.resource is Resource.USERS
    assert users_read.action == "read"
    assert channels_update.resource is Resource.CHANNELS
    assert channels_update.action == "update"
    assert await service.get(users_read.id) is users_read
    assert len(await service.list()) == 2
    assert await permissions.find_by_name("users:read") is users_read
    assert await permissions.name_exists("users:read")
    assert not await permissions.name_exists("users:delete")

    with pytest.raises(PermissionNameAlreadyTakenError):
        await service.create(name="users:read")

    updated = await service.update(
        users_read.id,
        name="users:delete",
        description="Can delete users",
    )
    assert updated.name == "users:delete"
    assert updated.resource is Resource.USERS
    assert updated.action == "delete"
    assert updated.description == "Can delete users"

    unchanged = await service.update(users_read.id, name="users:delete")
    assert unchanged.action == "delete"

    with pytest.raises(PermissionNameAlreadyTakenError):
        await service.update(users_read.id, name="channels:update")

    with pytest.raises(PermissionNotFoundError):
        await service.get(999)
    with pytest.raises(PermissionNotFoundError):
        await service.update(999, name="users:read")
    with pytest.raises(PermissionNotFoundError):
        await service.delete(999)

    await service.delete(channels_update.id)
    assert await permissions.find(channels_update.id) is None


@pytest.mark.parametrize(
    "name",
    [
        "usersread",
        "unknown:read",
        "users:",
        ":read",
        "users:read:extra",
        "Users:read",
        "users:Read",
        "users:read now",
        "users",
        "users:manage",
        "threads:write",
        "widgets:read",
        "users:read ",
    ],
)
async def test_permission_service_rejects_malformed_names(
    session: AsyncSession,
    name: str,
) -> None:
    """Accept only the resources and actions in the enums."""
    service = build_permission_service(session)

    with pytest.raises(InvalidPermissionNameError):
        await service.create(name=name)

    assert list(await service.list()) == []


async def test_permission_service_maps_name_race(
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Report a lost check-then-insert name race as a conflict."""
    service = build_permission_service(session)
    await service.create(name="users:read")

    async def name_missing(name: str) -> bool:
        return False

    monkeypatch.setattr(service.permissions, "name_exists", name_missing)

    with pytest.raises(PermissionNameAlreadyTakenError):
        await service.create(name="users:read")


async def test_role_permission_assignments(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Grant, list, sync and detach permissions for a role."""
    service = build_permission_service(session)
    roles = build_role_service(session)
    editor = await roles.create(name="Editor")
    viewer = await roles.create(name="Viewer")
    users_read = await service.create(name="users:read")
    threads_create = await service.create(name="threads:create")
    replies_delete = await service.create(name="replies:delete")

    assert list(await service.list_for_role(editor.id)) == []

    granted = await service.sync_permissions(
        editor.id,
        [users_read.id, threads_create.id],
    )
    assert {item.id for item in granted} == {users_read.id, threads_create.id}

    replaced = await service.sync_permissions(editor.id, [replies_delete.id])
    assert [item.id for item in replaced] == [replies_delete.id]

    cleared = await service.sync_permissions(editor.id, [])
    assert list(cleared) == []

    await service.sync_permissions(
        editor.id,
        [users_read.id, threads_create.id],
    )
    await service.detach_permission(editor.id, threads_create.id)
    assert {item.id for item in await service.list_for_role(editor.id)} == {
        users_read.id,
    }

    await service.detach_permission(editor.id, threads_create.id)
    assert {item.id for item in await service.list_for_role(editor.id)} == {
        users_read.id,
    }
    assert list(await service.list_for_role(viewer.id)) == []


async def test_role_permission_assignment_requires_existing_records(
    session: AsyncSession,
) -> None:
    """Reject grants involving missing roles or permissions."""
    service = build_permission_service(session)
    roles = build_role_service(session)
    editor = await roles.create(name="Editor")
    users_read = await service.create(name="users:read")

    with pytest.raises(RoleNotFoundError):
        await service.list_for_role(999)
    with pytest.raises(RoleNotFoundError):
        await service.sync_permissions(999, [users_read.id])
    with pytest.raises(RoleNotFoundError):
        await service.detach_permission(999, users_read.id)
    with pytest.raises(PermissionNotFoundError):
        await service.sync_permissions(editor.id, [999])
    with pytest.raises(PermissionNotFoundError):
        await service.detach_permission(editor.id, 999)

    assert list(await service.list_for_role(editor.id)) == []


async def test_user_permissions_flow_through_roles(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Collect a user's effective permissions without duplicates."""
    user = await create_user(session, dispatcher)
    permissions = build_permission_service(session)
    roles = build_role_service(session)
    editor = await roles.create(name="Editor")
    viewer = await roles.create(name="Viewer")
    users_read = await permissions.create(name="users:read")
    threads_create = await permissions.create(name="threads:create")
    replies_delete = await permissions.create(name="replies:delete")
    await permissions.sync_permissions(
        editor.id,
        [users_read.id, threads_create.id],
    )
    await permissions.sync_permissions(
        viewer.id,
        [threads_create.id, replies_delete.id],
    )
    await roles.sync_roles(user.id, [editor.id, viewer.id])

    effective = await permissions.list_for_user(user.id)

    assert [item.name for item in effective] == [
        "replies:delete",
        "threads:create",
        "users:read",
    ]
    assert len(effective) == 3

    with pytest.raises(UserNotFoundError):
        await permissions.list_for_user(999)

    await roles.detach_role(user.id, viewer.id)
    assert [item.name for item in await permissions.list_for_user(user.id)] == [
        "threads:create",
        "users:read",
    ]


async def test_deleting_a_permission_revokes_its_grants(
    session: AsyncSession,
) -> None:
    """Cascade permission deletions to the pivot table."""
    service = build_permission_service(session)
    roles = build_role_service(session)
    editor = await roles.create(name="Editor")
    users_read = await service.create(name="users:read")
    await service.sync_permissions(editor.id, [users_read.id])

    await service.delete(users_read.id)

    assert list(await service.list_for_role(editor.id)) == []


async def test_permission_actions(
    session: AsyncSession,
) -> None:
    """Create, update, delete and grant permissions through actions."""
    service = build_permission_service(session)
    roles = build_role_service(session)
    editor = await roles.create(name="Editor")
    create = CreatePermissionAction(service)
    update = UpdatePermissionAction(service)
    delete = DeletePermissionAction(service)
    sync = SyncRolePermissionsAction(service)
    detach = DetachRolePermissionAction(service)

    permission = await create.execute(
        name="users:read",
        description="Can read users",
    )
    other = await create.execute(name="users:create")

    assert permission.resource is Resource.USERS
    assert permission.action == "read"
    assert other.action == "create"

    updated = await update.execute(permission.id, name="users:update")
    assert updated.action == "update"

    granted = await sync.execute(editor.id, [permission.id, other.id])
    assert {item.id for item in granted} == {permission.id, other.id}

    await detach.execute(editor.id, other.id)
    assert {item.id for item in await service.list_for_role(editor.id)} == {
        permission.id,
    }

    await delete.execute(permission.id)
    assert await SqlPermissionRepository(session).find(permission.id) is None


async def test_permission_service_dispatches_events(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Dispatch permission lifecycle and grant events."""
    service = build_permission_service(session, dispatcher)
    roles = build_role_service(session)
    editor = await roles.create(name="Editor")
    dispatcher.events.clear()

    permission = await service.create(name="users:read")
    await service.update(permission.id, name="users:update")
    await service.sync_permissions(editor.id, [permission.id])
    await service.detach_permission(editor.id, permission.id)
    await service.detach_permission(editor.id, permission.id)
    await service.delete(permission.id)

    kinds = [type(event) for event in dispatcher.events]
    assert kinds == [
        PermissionCreated,
        PermissionUpdated,
        PermissionAssigned,
        PermissionUnassigned,
        PermissionDeleted,
    ]
    created = dispatcher.events[0]
    assert isinstance(created, PermissionCreated)
    assert created.permission_id == permission.id
    assert created.resource is Resource.USERS
    assigned = dispatcher.events[2]
    assert isinstance(assigned, PermissionAssigned)
    assert assigned.role_id == editor.id
    assert assigned.permission_id == permission.id


async def test_permission_factory(
    session: AsyncSession,
) -> None:
    """Build and persist permissions with derived resource and action."""
    factory = PermissionFactory(session)

    made = factory.make()
    assert made.name == f"{made.resource.value}:{made.action}"

    created = await factory.create()
    again = await factory.create()

    assert created.id is not None
    assert created.name.split(":")[0] == created.resource.value
    assert created.name.split(":")[1] == created.action
    assert created.name != again.name
    assert (
        await SqlPermissionRepository(session).find_by_name(created.name)
        is created
    )


async def test_rbac_seeder_creates_default_catalog_and_admin(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Seed admin, agent and user roles with grants and an admin."""
    seeder = RbacSeeder(
        config=Config(
            {
                "auth": {
                    "admin": {
                        "name": "Admin",
                        "email": "admin@example.com",
                        "password": "password123",
                    },
                },
            },
        ),
        users=SqlUserRepository(session),
        user_manager=build_user_service(session, dispatcher),
        role_manager=build_role_service(session),
        permission_manager=build_permission_service(session),
    )

    await seeder.run()
    seeded_permissions = await build_permission_service(session).list()
    by_name = {permission.name: permission for permission in seeded_permissions}
    by_name["ticket_notes:assign"].description = None
    by_name[
        "knowledge_bases:read"
    ].description = "Manage application knowledge base metadata."
    by_name[
        "knowledge_sources:read"
    ].description = "Manage approved knowledge sources."
    by_name["users:read"].description = "Custom administrator description."
    await session.flush()
    await seeder.run()

    roles = await build_role_service(session).list()
    assert {role.slug for role in roles} == {"admin", "agent", "user"}
    assert len({role.id for role in roles}) == 3

    permissions = await build_permission_service(session).list()
    assert len(permissions) == len(Resource) * len(PermissionAction)
    assert {permission.resource for permission in permissions} == set(
        Resource,
    )
    assert {permission.name for permission in permissions} == {
        permission_name_for(resource, action)
        for resource in Resource
        for action in PermissionAction
    }
    for permission in permissions:
        resource, action = parse_permission_name(permission.name)
        assert permission.resource == resource
        assert permission.action == action
        assert permission.description
        if permission.name == "users:read":
            assert permission.description == "Custom administrator description."
        else:
            assert permission.description == permission_description_for(
                resource,
                PermissionAction(action),
            )

    by_slug = {role.slug: role for role in roles}
    admin_grants = await build_permission_service(session).list_for_role(
        by_slug["admin"].id,
    )
    agent_grants = await build_permission_service(session).list_for_role(
        by_slug["agent"].id,
    )
    user_grants = await build_permission_service(session).list_for_role(
        by_slug["user"].id,
    )
    assert len(admin_grants) == len(Resource) * len(PermissionAction)
    assert {item.name for item in agent_grants} == {
        permission_name_for(resource, action)
        for resource, action in AGENT_PERMISSIONS
    }
    assert {item.name for item in user_grants} == {
        permission_name_for(resource, action)
        for resource, action in USER_PERMISSIONS
    }

    users = build_user_service(session, dispatcher)
    admin = await users.authenticate(
        email="admin@example.com",
        password="password123",
    )
    assigned = await build_role_service(session).list_for_user(admin.id)
    assert [role.slug for role in assigned] == ["admin"]


def test_access_helpers_fall_back_to_loaded_roles() -> None:
    """Derive access from loaded relationships when not attached."""
    user = build_user(user_id=1)
    role = Role(name="Editor", slug="editor")
    permission = Permission(
        name="users:read",
        resource=Resource.USERS,
        action="read",
    )
    vars(role)["permissions"] = [permission]
    vars(user)["roles"] = [role]

    assert role_slugs(user) == frozenset({"editor"})
    assert permission_names(user) == frozenset({"users:read"})
    assert has_permission(user, "users:read")
    assert not has_permission(user, "users:delete")
    assert not is_admin(user)

    attach_permissions(user, roles=["admin"], permissions=[])
    assert is_admin(user)
    assert has_permission(user, "users:delete")


async def test_sync_permissions_dispatches_only_changed_grants(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Dispatch grants for added permissions and revocations for dropped."""
    service = build_permission_service(session, dispatcher)
    roles = build_role_service(session)
    editor = await roles.create(name="Editor")
    read = await service.create(name="users:read")
    update = await service.create(name="users:update")
    await service.sync_permissions(editor.id, [read.id])
    dispatcher.events.clear()

    await service.sync_permissions(editor.id, [read.id, update.id])
    assert [type(event) for event in dispatcher.events] == [PermissionAssigned]
    dispatcher.events.clear()

    await service.sync_permissions(editor.id, [update.id])
    assert [type(event) for event in dispatcher.events] == [
        PermissionUnassigned,
    ]
    unassigned = dispatcher.events[0]
    assert isinstance(unassigned, PermissionUnassigned)
    assert unassigned.permission_id == read.id


def _rbac_seeder(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
    values: dict[str, object],
) -> RbacSeeder:
    """Build an RBAC seeder configured with ``values``."""
    return RbacSeeder(
        config=Config(values),
        users=SqlUserRepository(session),
        user_manager=build_user_service(session, dispatcher),
        role_manager=build_role_service(session),
        permission_manager=build_permission_service(session),
    )


async def test_rbac_seeder_requires_admin_password_outside_local(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Refuse to seed a default administrator without a configured password."""
    seeder = _rbac_seeder(
        session,
        dispatcher,
        {
            "app": {"env": "production"},
            "auth": {
                "admin": {
                    "name": "Admin",
                    "email": "admin@example.com",
                    "password": "",
                    "local_password": "password123",
                },
            },
        },
    )

    with pytest.raises(RuntimeError, match="ADMIN_PASSWORD"):
        await seeder.run()


async def test_rbac_seeder_uses_local_password_in_local(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Fall back to the documented local password in the local environment."""
    seeder = _rbac_seeder(
        session,
        dispatcher,
        {
            "app": {"env": "local"},
            "auth": {
                "admin": {
                    "name": "Admin",
                    "email": "admin@example.com",
                    "password": "",
                    "local_password": "password123",
                },
            },
        },
    )

    await seeder.run()

    admin = await build_user_service(session, dispatcher).authenticate(
        email="admin@example.com",
        password="password123",
    )
    assert admin.email == "admin@example.com"


async def test_grant_changes_evict_cached_access_of_role_holders(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Evict cached access data as soon as a role's grants change."""
    cache = MemoryCache()
    user = await create_user(session, dispatcher)
    permissions = build_permission_service(session, dispatcher, cache=cache)
    roles = build_role_service(session, dispatcher)
    editor = await roles.create(name="Editor")
    permission = await permissions.create(name="users:read")
    await roles.sync_roles(user.id, [editor.id])
    await cache.set(user_cache_key(user.id), "cached")

    await permissions.sync_permissions(editor.id, [permission.id])
    assert await cache.get(user_cache_key(user.id)) is None

    await cache.set(user_cache_key(user.id), "cached")
    await permissions.detach_permission(editor.id, permission.id)
    assert await cache.get(user_cache_key(user.id)) is None

    await cache.set(user_cache_key(user.id), "cached")
    await permissions.sync_permissions(editor.id, [permission.id])
    await permissions.delete(permission.id)
    assert await cache.get(user_cache_key(user.id)) is None


def test_every_resource_and_action_combination_is_a_valid_name() -> None:
    """Build every name from the enums, and nothing else."""
    names = [
        f"{resource.value}:{action.value}"
        for resource in Resource
        for action in PermissionAction
    ]

    assert len(names) == len(Resource) * len(PermissionAction)
    assert {action.value for action in PermissionAction} == {
        "read",
        "create",
        "update",
        "delete",
        "assign",
    }
    for name in names:
        resource, action = parse_permission_name(name)
        assert f"{resource.value}:{action}" == name


async def test_permission_options_list_the_enum_values() -> None:
    """Offer every resource and the four standard actions for a name."""
    admin = User(id=1, name="Ada", email="ada@example.com", password="hash")
    user = attach_permissions(admin, roles=("admin",), permissions=())

    options = await PermissionController().options(
        current=user,
        policy=PermissionPolicy(),
    )

    assert options.resources == [resource.value for resource in Resource]
    assert options.actions == ["read", "create", "update", "delete", "assign"]
