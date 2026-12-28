"""User authorization policy.

This module implements the user authorization policy.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.enums.permission_action import PermissionAction
from ignite.app.enums.resource import Resource
from ignite.app.policies.access import (
    allows_action,
    allows_owned_action,
    is_admin,
)

if TYPE_CHECKING:
    from ignite.app.models.user import User


class UserPolicy:
    """Determine which user records an authenticated user may access.

    Users may act on their own record with the matching permission;
    administrators may act on every record.
    """

    def view_any(self, user: User) -> bool:
        """Allow listing user records with the read permission.

        Args:
            user: User record.

        Returns:
            Whether the condition holds.
        """
        return allows_action(user, Resource.USERS, PermissionAction.READ)

    def can_list_all(self, user: User) -> bool:
        """Return whether the caller may list every user record.

        Ordinary users may list only their own record. Administrators may
        browse the complete directory.

        Args:
            user: Authenticated user.

        Returns:
            Whether the caller may receive the full user listing.
        """
        return is_admin(user)

    def view(self, user: User, record: User) -> bool:
        """Allow viewing only one's own record with the read permission.

        Args:
            user: User record.
            record: Record to inspect.

        Returns:
            Whether the condition holds.
        """
        return allows_owned_action(
            user,
            Resource.USERS,
            PermissionAction.READ,
            record.id,
        )

    def view_profile(self, _user: User, _record: User) -> bool:
        """Allow any signed-in user to see another user's public profile.

        The public profile omits the email address.

        Args:
            _user: User record.
            _record: Record to inspect.

        Returns:
            Whether the condition holds.
        """
        return True

    def view_activity(self, user: User, record: User) -> bool:
        """Allow the profile owner or an administrator to view activity.

        Args:
            user: Authenticated user.
            record: User whose history is requested.

        Returns:
            Whether the user may view this activity timeline.
        """
        return allows_owned_action(
            user,
            Resource.USERS,
            PermissionAction.READ,
            record.id,
        )

    def update(self, user: User, record: User) -> bool:
        """Allow updating only one's own record with the update permission.

        Args:
            user: User record.
            record: Record to persist.

        Returns:
            Whether the condition holds.
        """
        return allows_owned_action(
            user,
            Resource.USERS,
            PermissionAction.UPDATE,
            record.id,
        )

    def delete(self, user: User, record: User) -> bool:
        """Allow deleting only one's own record with the delete permission.

        Args:
            user: User record.
            record: Record to delete.

        Returns:
            Whether the condition holds.
        """
        return allows_owned_action(
            user,
            Resource.USERS,
            PermissionAction.DELETE,
            record.id,
        )

    def create(self, user: User) -> bool:
        """Allow creating accounts only with the users create permission.

        Args:
            user: User record.

        Returns:
            Whether the condition holds.
        """
        return allows_action(user, Resource.USERS, PermissionAction.CREATE)

    def manage_roles(self, user: User, _record: User) -> bool:
        """Allow assigning or revoking roles only with the roles permission.

        Role assignments grant access, so they are never allowed
        through ownership of one's own record alone.

        Args:
            user: User record.
            _record: Record to inspect.

        Returns:
            Whether the condition holds.
        """
        return allows_action(user, Resource.ROLES, PermissionAction.UPDATE)
