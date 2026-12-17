"""Missing role exception.

This module implements the missing role exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class RoleNotFoundError(ApplicationError):
    """Raised when a role cannot be found.

    Attributes:
        role_id: Identifier of the role.
    """

    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "role_not_found"

    def __init__(self, role_id: int | None = None) -> None:
        """Build the error for ``role_id``, when one is known.

        Args:
            role_id: Identifier of the role.
        """
        self.role_id = role_id
        message = (
            f"Role {role_id} not found."
            if role_id is not None
            else "Role not found."
        )
        super().__init__(message)
