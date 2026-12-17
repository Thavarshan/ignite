"""Duplicate permission name exception.

This module implements the duplicate permission name exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class PermissionNameAlreadyTakenError(ApplicationError):
    """Raised when a permission name is already in use.

    Attributes:
        name: Name already in use.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "permission_name_already_taken"

    def __init__(self, name: str) -> None:
        """Build the error for ``name``.

        Args:
            name: Name already in use.
        """
        self.name = name
        super().__init__(f"The permission name {name} is already taken.")
