"""Invalid permission name exception.

This module implements the invalid permission name exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class InvalidPermissionNameError(ApplicationError):
    """Raised when a permission name is not ``<resource>:<action>``.

    Attributes:
        name: Name supplied by the caller.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_permission_name"

    def __init__(self, name: str) -> None:
        """Build the error for ``name``.

        Args:
            name: Name supplied by the caller.
        """
        self.name = name
        super().__init__(
            f"The permission name {name} must be in the format "
            "'<resource>:<action>', for example 'users:read'.",
        )
