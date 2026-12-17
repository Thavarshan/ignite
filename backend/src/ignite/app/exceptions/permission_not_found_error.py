"""Missing permission exception.

This module implements the missing permission exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class PermissionNotFoundError(ApplicationError):
    """Raised when a permission cannot be found.

    Attributes:
        permission_id: Identifier of the permission.
    """

    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "permission_not_found"

    def __init__(self, permission_id: int | None = None) -> None:
        """Build the error for ``permission_id``, when one is known.

        Args:
            permission_id: Identifier of the permission.
        """
        self.permission_id = permission_id
        message = (
            f"Permission {permission_id} not found."
            if permission_id is not None
            else "Permission not found."
        )
        super().__init__(message)
