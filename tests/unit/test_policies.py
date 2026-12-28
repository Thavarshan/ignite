"""Tests for the channel, thread, reply and user authorization policies."""

from uuid import uuid4

from ignite.app.enums.role import Role
from ignite.app.models.user import User
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.policies.access import attach_permissions
from ignite.app.policies.channel import ChannelPolicy
from ignite.app.policies.reply import ReplyPolicy
from ignite.app.policies.thread import ThreadPolicy
from ignite.app.policies.user import UserPolicy
from ignite.app.policies.workflow_run import WorkflowRunPolicy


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


def test_channel_mutations_require_permissions_or_administrator() -> None:
    """Channel mutations honor RBAC permissions and the admin bypass."""
    policy = ChannelPolicy()
    member = make_user(
        1,
        permissions=("channels:create", "channels:update", "channels:delete"),
    )
    without_permission = make_user(3)
    admin = make_user(2, roles=(Role.ADMIN.value,))

    assert policy.create(member)
    assert policy.update(member, None)
    assert policy.delete(member, None)
    assert not policy.create(without_permission)
    assert not policy.update(without_permission, None)
    assert not policy.delete(without_permission, None)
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


def test_user_activity_requires_read_permission_and_ownership() -> None:
    """Users need read permission for their activity; admins may view all."""
    policy = UserPolicy()
    owner = make_user(1, permissions=("users:read",))
    without_permission = make_user(2)
    admin = make_user(3, roles=(Role.ADMIN.value,))

    assert policy.view_activity(owner, owner)
    assert not policy.view_activity(without_permission, without_permission)
    assert not policy.view_activity(owner, make_user(2))
    assert policy.view_activity(admin, owner)


def test_user_administrator_may_view_any_record() -> None:
    """Administrators may view every user record."""
    policy = UserPolicy()
    admin = make_user(1, roles=(Role.ADMIN.value,))

    assert policy.view(admin, make_user(2))


def test_only_administrators_may_list_all_users() -> None:
    """Keep user-list scoping in the policy and limit it to admins."""
    policy = UserPolicy()

    member = make_user(1, permissions=("users:read",))
    admin = make_user(2, roles=(Role.ADMIN.value,))

    assert not policy.can_list_all(member)
    assert not policy.can_list_all(
        make_user(3, roles=(Role.AGENT.value,), permissions=("users:read",)),
    )
    assert policy.can_list_all(admin)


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


def test_workflow_run_policy_requires_permissions_and_ownership() -> None:
    """Require RBAC permission plus ownership for ordinary users."""
    policy = WorkflowRunPolicy()
    record = WorkflowRunRecord(
        id=uuid4(),
        user_id=2,
        prompt="test prompt",
    )
    owner = make_user(2, permissions=("workflows:read",))
    without_permission = make_user(2)
    stranger = make_user(3, permissions=("workflows:read",))
    creator = make_user(4, permissions=("workflows:create",))
    admin = make_user(1, roles=(Role.ADMIN.value,))

    assert policy.view_any(owner)
    assert not policy.view_any(without_permission)
    assert policy.view(owner, record)
    assert not policy.view(without_permission, record)
    assert not policy.view(stranger, record)
    assert policy.create(creator)
    assert not policy.create(without_permission)
    assert policy.view_any(admin)
    assert policy.view(admin, record)
