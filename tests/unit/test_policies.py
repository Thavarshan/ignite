"""Tests for the channel, thread, reply and user authorization policies."""

from types import SimpleNamespace
from typing import TYPE_CHECKING, cast

from ignite.app.enums.role import Role
from ignite.app.models.user import User
from ignite.app.policies.access import attach_permissions
from ignite.app.policies.channel import ChannelPolicy
from ignite.app.policies.reply import ReplyPolicy
from ignite.app.policies.thread import ThreadPolicy
from ignite.app.policies.user import UserPolicy
from ignite.app.policies.workflow_run import WorkflowRunPolicy

if TYPE_CHECKING:
    from ignite.app.models.workflow_run import WorkflowRunRecord


def make_user(
    user_id: int,
    *,
    permissions: tuple[str, ...] = (),
    roles: tuple[str, ...] = (),
) -> User:
    """Build an unpersisted user with the given roles and permissions."""
    user = User(
        id=user_id,
        name=f"user{user_id}",
        email=f"user{user_id}@example.com",
        password="hashed",  # pragma: allowlist secret
    )
    return attach_permissions(user, roles=roles, permissions=permissions)


def test_channel_mutations_require_administrator() -> None:
    """Only administrators may create, update or delete channels."""
    policy = ChannelPolicy()
    member = make_user(1, permissions=("channels:create", "channels:update"))
    admin = make_user(2, roles=(Role.ADMIN.value,))

    assert not policy.create(member)
    assert not policy.update(member, None)
    assert not policy.delete(member, None)
    assert policy.create(admin)
    assert policy.update(admin, None)
    assert policy.delete(admin, None)


def test_channel_listing_requires_read_permission() -> None:
    """Listing channels requires the channels read permission."""
    policy = ChannelPolicy()

    assert policy.view_any(make_user(1, permissions=("channels:read",)))
    assert not policy.view_any(make_user(2))


def test_thread_owner_may_update_with_permission() -> None:
    """Owners may update their thread only when they hold the permission."""
    policy = ThreadPolicy()
    owner = make_user(1, permissions=("threads:update",))
    stranger = make_user(2, permissions=("threads:update",))
    without_permission = make_user(3)

    assert policy.update(owner, owner.id)
    assert not policy.update(stranger, owner.id)
    assert not policy.update(without_permission, without_permission.id)


def test_thread_administrator_bypasses_ownership() -> None:
    """Administrators may update and delete any thread."""
    policy = ThreadPolicy()
    admin = make_user(1, roles=(Role.ADMIN.value,))

    assert policy.update(admin, 99)
    assert policy.delete(admin, 99)


def test_reply_delete_requires_ownership_and_permission() -> None:
    """Deleting a reply requires owning it and the delete permission."""
    policy = ReplyPolicy()
    author = make_user(1, permissions=("replies:delete",))
    stranger = make_user(2, permissions=("replies:delete",))

    assert policy.delete(author, author.id)
    assert not policy.delete(stranger, author.id)
    assert not policy.delete(make_user(3), 3)


def test_user_may_view_only_their_own_record() -> None:
    """Viewing a user record requires the read permission and ownership."""
    policy = UserPolicy()
    user = make_user(1, permissions=("users:read",))
    other = make_user(2, permissions=("users:read",))

    assert policy.view(user, user)
    assert not policy.view(user, other)
    assert not policy.view(make_user(3), make_user(3))


def test_user_administrator_may_view_any_record() -> None:
    """Administrators may view every user record."""
    policy = UserPolicy()
    admin = make_user(1, roles=(Role.ADMIN.value,))

    assert policy.view(admin, make_user(2))


def test_user_create_requires_the_users_create_permission() -> None:
    """Creating accounts requires the users create permission."""
    policy = UserPolicy()

    assert policy.create(make_user(1, permissions=("users:create",)))
    assert not policy.create(make_user(2, permissions=("users:read",)))
    assert policy.create(make_user(3, roles=(Role.ADMIN.value,)))


def test_user_update_and_delete_require_ownership_and_permission() -> None:
    """Updating or deleting a user requires ownership and the permission."""
    policy = UserPolicy()
    user = make_user(1, permissions=("users:update", "users:delete"))
    other = make_user(2, permissions=("users:update", "users:delete"))

    assert policy.update(user, user)
    assert policy.delete(user, user)
    assert not policy.update(user, other)
    assert not policy.delete(user, other)


def test_user_role_management_requires_roles_permission() -> None:
    """Managing roles needs the roles permission, not ownership alone."""
    policy = UserPolicy()
    owner = make_user(1, permissions=("users:update",))
    role_manager = make_user(2, permissions=("roles:update",))

    assert not policy.manage_roles(owner, owner)
    assert policy.manage_roles(role_manager, owner)


def test_workflow_run_owner_and_administrator_may_view_the_run() -> None:
    """Owners and administrators may view a run; other users may not."""
    policy = WorkflowRunPolicy()
    record = cast("WorkflowRunRecord", SimpleNamespace(user_id=2))

    assert policy.view(make_user(2), record)
    assert policy.view(make_user(1, roles=(Role.ADMIN.value,)), record)
    assert not policy.view(make_user(3), record)
