"""Permission action enum.

This module implements the standard actions permissions can name.
Permission names join a resource and an action with a colon, as in
``threads:create``.
"""

from enum import StrEnum


class PermissionAction(StrEnum):
    """A standard action a permission can grant on a resource.

    Attributes:
        READ: Read or list records.
        CREATE: Create records.
        UPDATE: Update records.
        DELETE: Delete records.
        ASSIGN: Assign records to users or queues.
    """

    READ = "read"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    ASSIGN = "assign"
