"""Permission access helpers for policies.

This module implements reading the role slugs and effective
permission names attached to an authenticated user. The auth
service attaches them when a token is resolved (including in
cached user snapshots), so policy checks stay synchronous and
never trigger lazy relationship loading. Users without attached
access information have no roles or permissions: checks fail
closed, except that the ``admin`` role bypasses every check.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.enums.role import Role

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ignite.app.enums.permission_action import PermissionAction
    from ignite.app.models.user import User

ADMIN_ROLE = Role.ADMIN.value


def attach_permissions(
    user: User,
    *,
    roles: Iterable[str],
    permissions: Iterable[str],
) -> User:
    """Attach role slugs and permission names to ``user``.

    Args:
        user: Authenticated user to enrich.
        roles: Role slugs assigned to the user.
        permissions: Effective permission names held by the user.

    Returns:
        The same user, enriched for policy checks.
    """
    user.role_slugs = frozenset(roles)
    user.permission_names = frozenset(permissions)
    return user


def role_slugs(user: User) -> frozenset[str]:
    """Return the slugs of the roles assigned to ``user``.

    Args:
        user: Authenticated user.

    Returns:
        Role slugs attached to the user, or loaded alongside it.
    """
    attached = user.__dict__.get("role_slugs")
    if attached is not None:
        return frozenset(attached)
    roles = user.__dict__.get("roles") or ()
    return frozenset(role.slug for role in roles)


def permission_names(user: User) -> frozenset[str]:
    """Return the effective permission names held by ``user``.

    Args:
        user: Authenticated user.

    Returns:
        Permission names attached to the user, or derived from
        its already-loaded roles and their loaded permissions.
    """
    attached = user.__dict__.get("permission_names")
    if attached is not None:
        return frozenset(attached)
    names: set[str] = set()
    for role in user.__dict__.get("roles") or ():
        for permission in role.__dict__.get("permissions") or ():
            names.add(permission.name)
    return frozenset(names)


def is_admin(user: User) -> bool:
    """Return whether ``user`` holds the ``admin`` role.

    Args:
        user: Authenticated user.

    Returns:
        Whether the user is an administrator.
    """
    return ADMIN_ROLE in role_slugs(user)


def permission_name_for(resource: str, action: PermissionAction) -> str:
    """Return the ``<resource>:<action>`` name of a permission.

    Args:
        resource: Resource the permission targets.
        action: Action the permission grants.

    Returns:
        The permission name, such as ``threads:create``.
    """
    return f"{resource}:{action.value}"


def has_permission(user: User, permission: str) -> bool:
    """Return whether ``user`` may perform ``permission``.

    Administrators may perform every action.

    Args:
        user: Authenticated user.
        permission: Permission name, such as ``users:read``.

    Returns:
        Whether the user is an admin or holds the permission.
    """
    return is_admin(user) or permission in permission_names(user)


def allows_action(
    user: User,
    resource: str,
    action: PermissionAction,
) -> bool:
    """Return whether ``user`` may perform an action on a resource.

    Administrators may perform every action.

    Args:
        user: Authenticated user.
        resource: Resource the permission targets.
        action: Action being authorized.

    Returns:
        Whether the user is an administrator or holds the permission.
    """
    return has_permission(user, permission_name_for(resource, action))


def allows_owned_action(
    user: User,
    resource: str,
    action: PermissionAction,
    owner_id: int,
) -> bool:
    """Return whether ``user`` may perform ``action`` on a record they own.

    Administrators may act on every record. Other users need the matching
    ``<resource>:<action>`` permission and must own the record.

    Args:
        user: Authenticated user.
        resource: Resource the record belongs to.
        action: Action being authorized.
        owner_id: Identifier of the user who owns the record.

    Returns:
        Whether the user may perform the action.
    """
    return is_admin(user) or (
        allows_action(user, resource, action) and user.id == owner_id
    )
