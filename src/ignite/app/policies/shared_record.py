"""Shared record policy for reference-data resources.

This module implements the policy base for resources that are
not owned by one user, such as roles and permissions.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ignite.app.enums.permission_action import PermissionAction
from ignite.app.policies.access import has_permission, permission_name_for

if TYPE_CHECKING:
    from ignite.app.models.user import User


class SharedRecordPolicy:
    """Authorize access to shared reference-data records.

    Access requires the matching ``<resource>:<action>``
    permission, named by each subclass's ``resource``;
    administrators bypass every check through ``has_permission``.
    """

    resource: str = ""

    def view_any(self, user: User) -> bool:
        """Allow listing records with the read permission.

        Args:
            user: User record.

        Returns:
            Whether the condition holds.
        """
        return has_permission(
            user,
            permission_name_for(self.resource, PermissionAction.READ),
        )

    def view(self, user: User, _record: object) -> bool:
        """Allow viewing any record with the read permission.

        Args:
            user: User record.
            _record: Record to inspect.

        Returns:
            Whether the condition holds.
        """
        return has_permission(
            user,
            permission_name_for(self.resource, PermissionAction.READ),
        )

    def create(self, user: User) -> bool:
        """Allow creating a record with the create permission.

        Args:
            user: User record.

        Returns:
            Whether the condition holds.
        """
        return has_permission(
            user,
            permission_name_for(self.resource, PermissionAction.CREATE),
        )

    def update(self, user: User, _record: Any) -> bool:
        """Allow updating any record with the update permission.

        Args:
            user: User record.
            _record: Record to inspect.

        Returns:
            Whether the condition holds.
        """
        return has_permission(
            user,
            permission_name_for(self.resource, PermissionAction.UPDATE),
        )

    def delete(self, user: User, _record: Any) -> bool:
        """Allow deleting any record with the delete permission.

        Args:
            user: User record.
            _record: Record to inspect.

        Returns:
            Whether the condition holds.
        """
        return has_permission(
            user,
            permission_name_for(self.resource, PermissionAction.DELETE),
        )
