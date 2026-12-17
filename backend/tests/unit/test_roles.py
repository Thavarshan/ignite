"""Tests for roles, their policies, services, actions and factory."""

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.actions.create_role import CreateRoleAction
from ignite.app.actions.delete_role import DeleteRoleAction
from ignite.app.actions.detach_user_role import DetachUserRoleAction
from ignite.app.actions.sync_user_roles import SyncUserRolesAction
from ignite.app.actions.update_role import UpdateRoleAction
from ignite.app.events import (
    RoleAssigned,
    RoleCreated,
    RoleDeleted,
    RoleUnassigned,
    RoleUpdated,
)
from ignite.app.exceptions import (
    BuiltInRoleError,
    LastAdministratorError,
    RoleNotFoundError,
    RoleSlugAlreadyTakenError,
    UserNotFoundError,
)
from ignite.app.http.requests.store_role import StoreRoleRequest
from ignite.app.http.requests.sync_user_roles import SyncUserRolesRequest
from ignite.app.http.requests.update_role import UpdateRoleRequest
from ignite.app.http.resources.role import RoleResource
from ignite.app.http.resources.roles import RolesResource
from ignite.app.models.role import Role
from ignite.app.models.user import User
from ignite.app.policies.access import attach_permissions
from ignite.app.policies.role import RolePolicy
from ignite.app.policies.user import UserPolicy
from ignite.app.repositories.role import SqlRoleRepository
from ignite.database.factories.role import RoleFactory
from tests.unit.fakes import (
    RecordingDispatcher,
    build_role_service,
    build_user,
    build_user_service,
)


async def create_user(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> User:
    """Persist a user to assign roles to."""
    users = build_user_service(session, dispatcher)
    return await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )


def test_role_exceptions() -> None:
    """Expose role identifiers and slug conflicts in errors."""
    role_error = RoleNotFoundError(7)
    slug_error = RoleSlugAlreadyTakenError("editor")

    assert role_error.role_id == 7
    assert str(role_error) == "Role 7 not found."
    assert str(RoleNotFoundError()) == "Role not found."
    assert slug_error.slug == "editor"
    assert slug_error.status_code == 422
    assert "editor" in str(slug_error)
    assert slug_error.code == "role_slug_already_taken"


def test_role_policy_allows_permission_holders() -> None:
    """Allow shared role data to users holding the permission."""
    owner = build_user(user_id=1)
    other = build_user(user_id=2, email="grace@example.com")
    attach_permissions(
        owner,
        roles=["user"],
        permissions=[
            "roles:read",
            "roles:create",
            "roles:update",
            "roles:delete",
        ],
    )
    role = Role(name="Editor", slug="editor")

    assert not RolePolicy().view(other, role)
    assert not RolePolicy().create(other)
    assert not RolePolicy().update(other, role)
    assert not RolePolicy().delete(other, role)
    assert RolePolicy().view(owner, role)
    assert RolePolicy().delete(owner, role)


def test_role_requests_never_accept_a_slug() -> None:
    """Generate slugs in the service layer, never from payloads."""
    assert "slug" not in StoreRoleRequest.model_fields
    assert "slug" not in UpdateRoleRequest.model_fields

    with pytest.raises(ValidationError):
        StoreRoleRequest.model_validate(
            {"name": "Editor", "slug": "editor"},
        )
    with pytest.raises(ValidationError):
        UpdateRoleRequest.model_validate({"slug": "editor"})


def test_sync_request_defaults_to_no_roles() -> None:
    """Syncing without identifiers clears the assignments."""
    assert SyncUserRolesRequest.model_validate({}).role_ids == []
    assert SyncUserRolesRequest.model_validate(
        {"role_ids": [1, 1, 2]},
    ).role_ids == [1, 1, 2]


async def test_role_resource_serialises_a_role(
    session: AsyncSession,
) -> None:
    """Build role resources from role records."""
    service = build_role_service(session)
    role = await service.create(name="Editor", description="Can edit")

    single = RoleResource.model_validate(role)
    collection = RolesResource(data=[single])

    assert single.slug == "editor"
    assert single.description == "Can edit"
    assert collection.data[0].id == role.id


async def test_role_service_crud(
    session: AsyncSession,
) -> None:
    """Create, list, update and delete roles with generated slugs."""
    service = build_role_service(session)
    roles = SqlRoleRepository(session)

    assert list(await service.list()) == []
    with pytest.raises(RoleNotFoundError):
        await service.first()

    role = await service.create(name="Editor", description="Can edit")
    duplicate = await service.create(name="Editor")
    symbols = await service.create(name="Café & Tea!")
    fallback = await service.create(name="!!!")

    assert role.slug == "editor"
    assert duplicate.slug == "editor-2"
    assert symbols.slug == "cafe-tea"
    assert fallback.slug == "role"
    assert await service.get(role.id) is role
    assert await service.first() is role
    assert len(await service.list()) == 4
    assert await roles.find_by_slug("editor") is role
    assert await roles.slug_exists("editor")
    assert not await roles.slug_exists("missing")

    kept = await service.update(duplicate.id, name="Editor")
    assert kept.slug == "editor-2"

    updated = await service.update(
        role.id,
        name="Publisher",
        description="Can publish",
    )
    assert updated.name == "Publisher"
    assert updated.slug == "publisher"
    assert updated.description == "Can publish"

    unchanged = await service.update(role.id, name="Publisher")
    assert unchanged.slug == "publisher"

    collided = await service.update(symbols.id, name="Publisher")
    assert collided.slug == "publisher-2"

    with pytest.raises(RoleNotFoundError):
        await service.get(999)
    with pytest.raises(RoleNotFoundError):
        await service.update(999, name="Nobody")
    with pytest.raises(RoleNotFoundError):
        await service.delete(999)

    await service.delete(role.id)
    assert await roles.find(role.id) is None


async def test_role_service_maps_slug_race(
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Report a lost check-then-insert slug race as a conflict."""
    service = build_role_service(session)
    await service.create(name="Editor")

    async def slug_missing(slug: str) -> bool:
        return False

    monkeypatch.setattr(service.roles, "slug_exists", slug_missing)

    with pytest.raises(RoleSlugAlreadyTakenError):
        await service.create(name="Editor")


async def test_role_assignments(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Assign, list, sync and detach roles for a user."""
    user = await create_user(session, dispatcher)
    service = build_role_service(session)
    editor = await service.create(name="Editor")
    viewer = await service.create(name="Viewer")
    admin = await service.create(name="Admin")

    assert list(await service.list_for_user(user.id)) == []

    assigned = await service.sync_roles(user.id, [editor.id, viewer.id])
    assert {role.id for role in assigned} == {editor.id, viewer.id}

    backup = await build_user_service(session, dispatcher).create(
        name="Grace",
        email="grace@example.com",
        password="password123",
    )
    await service.sync_roles(backup.id, [admin.id])

    replaced = await service.sync_roles(user.id, [admin.id, admin.id])
    assert [role.id for role in replaced] == [admin.id]
    assert {role.id for role in await service.list_for_user(user.id)} == {
        admin.id,
    }

    cleared = await service.sync_roles(user.id, [])
    assert list(cleared) == []

    await service.sync_roles(user.id, [editor.id, viewer.id])
    await service.detach_role(user.id, editor.id)
    assert {role.id for role in await service.list_for_user(user.id)} == {
        viewer.id,
    }

    await service.detach_role(user.id, editor.id)
    assert {role.id for role in await service.list_for_user(user.id)} == {
        viewer.id,
    }


async def test_role_assignment_requires_existing_records(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject assignments involving missing users or roles."""
    user = await create_user(session, dispatcher)
    service = build_role_service(session)
    editor = await service.create(name="Editor")

    with pytest.raises(UserNotFoundError):
        await service.list_for_user(999)
    with pytest.raises(UserNotFoundError):
        await service.sync_roles(999, [editor.id])
    with pytest.raises(UserNotFoundError):
        await service.detach_role(999, editor.id)
    with pytest.raises(RoleNotFoundError):
        await service.sync_roles(user.id, [999])
    with pytest.raises(RoleNotFoundError):
        await service.detach_role(user.id, 999)

    assert list(await service.list_for_user(user.id)) == []


async def test_deleting_a_role_removes_its_assignments(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Cascade role deletions to the pivot table."""
    user = await create_user(session, dispatcher)
    service = build_role_service(session)
    editor = await service.create(name="Editor")
    await service.sync_roles(user.id, [editor.id])

    await service.delete(editor.id)

    assert list(await service.list_for_user(user.id)) == []


async def test_role_actions(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Create, update, delete and assign roles through actions."""
    user = await create_user(session, dispatcher)
    service = build_role_service(session)
    create = CreateRoleAction(service)
    update = UpdateRoleAction(service)
    delete = DeleteRoleAction(service)
    sync = SyncUserRolesAction(service)
    detach = DetachUserRoleAction(service)

    role = await create.execute(name="Editor", description="Can edit")
    other = await create.execute(name="Viewer")

    assert role.slug == "editor"
    assert other.slug == "viewer"

    updated = await update.execute(role.id, name="Publisher")
    assert updated.slug == "publisher"

    assigned = await sync.execute(user.id, [role.id, other.id])
    assert {item.id for item in assigned} == {role.id, other.id}

    await detach.execute(user.id, other.id)
    assert {item.id for item in await service.list_for_user(user.id)} == {
        role.id,
    }

    await delete.execute(role.id)
    assert await SqlRoleRepository(session).find(role.id) is None


async def test_role_factory(
    session: AsyncSession,
) -> None:
    """Build and persist role instances with unique slugs."""
    factory = RoleFactory(session)

    made = factory.make()
    assert made.name
    assert made.slug

    created = await factory.create()
    again = await factory.create()

    assert created.id is not None
    assert created.slug != again.slug
    assert (
        await SqlRoleRepository(session).find_by_slug(
            created.slug,
        )
        is created
    )


async def test_role_service_dispatches_events(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Dispatch role lifecycle and assignment events."""
    user = await create_user(session, dispatcher)
    service = build_role_service(session, dispatcher)
    dispatcher.events.clear()

    role = await service.create(name="Editor", description="Can edit")
    await service.update(role.id, name="Publisher")
    await service.sync_roles(user.id, [role.id])
    await service.detach_role(user.id, role.id)
    await service.detach_role(user.id, role.id)
    await service.delete(role.id)

    kinds = [type(event) for event in dispatcher.events]
    assert kinds == [
        RoleCreated,
        RoleUpdated,
        RoleAssigned,
        RoleUnassigned,
        RoleDeleted,
    ]
    created = dispatcher.events[0]
    assert isinstance(created, RoleCreated)
    assert created.role_id == role.id
    assert created.slug == "editor"
    assigned = dispatcher.events[2]
    assert isinstance(assigned, RoleAssigned)
    assert assigned.user_id == user.id
    assert assigned.role_id == role.id


def test_role_assignment_requires_roles_update() -> None:
    """Refuse role grants to users who only hold users:update."""
    owner = build_user(user_id=1)
    attach_permissions(owner, roles=["user"], permissions=["users:update"])
    manager = build_user(user_id=2, email="grace@example.com")
    attach_permissions(
        manager,
        roles=["editor"],
        permissions=["roles:update"],
    )

    assert not UserPolicy().manage_roles(owner, owner)
    assert UserPolicy().manage_roles(manager, owner)


async def test_sync_roles_dispatches_only_changed_assignments(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Dispatch assignments for added roles and removals for dropped ones."""
    user = await create_user(session, dispatcher)
    service = build_role_service(session, dispatcher)
    editor = await service.create(name="Editor")
    viewer = await service.create(name="Viewer")
    await service.sync_roles(user.id, [editor.id])
    dispatcher.events.clear()

    await service.sync_roles(user.id, [editor.id, viewer.id])
    assert [type(event) for event in dispatcher.events] == [RoleAssigned]
    dispatcher.events.clear()

    await service.sync_roles(user.id, [viewer.id])
    assert [type(event) for event in dispatcher.events] == [RoleUnassigned]
    unassigned = dispatcher.events[0]
    assert isinstance(unassigned, RoleUnassigned)
    assert unassigned.role_id == editor.id


async def test_built_in_roles_cannot_be_deleted_or_renamed(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Protect built-in roles while still allowing description edits."""
    service = build_role_service(session, dispatcher)
    admin = await service.create(name="Admin")

    with pytest.raises(BuiltInRoleError):
        await service.delete(admin.id)
    with pytest.raises(BuiltInRoleError):
        await service.update(admin.id, name="Superuser")

    described = await service.update(admin.id, description="Full access")
    assert described.slug == "admin"
    assert described.description == "Full access"


async def test_last_administrator_keeps_the_admin_role(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Refuse changes that would leave no administrator."""
    service = build_role_service(session, dispatcher)
    users = build_user_service(session, dispatcher)
    admin_role = await service.create(name="Admin")
    solo = await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    await service.sync_roles(solo.id, [admin_role.id])

    with pytest.raises(LastAdministratorError):
        await service.sync_roles(solo.id, [])
    with pytest.raises(LastAdministratorError):
        await service.detach_role(solo.id, admin_role.id)
    with pytest.raises(LastAdministratorError):
        await users.delete(solo.id)

    other = await users.create(
        name="Grace",
        email="grace@example.com",
        password="password123",
    )
    await service.sync_roles(other.id, [admin_role.id])

    await service.detach_role(solo.id, admin_role.id)
    assert await service.list_for_user(solo.id) == []
