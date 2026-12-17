"""Built-in role protection exception.

This module implements the built-in role protection exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class BuiltInRoleError(ApplicationError):
    """Raised when a change would alter a built-in role.

    Built-in roles back the predefined ``Role`` enum, so they cannot be
    deleted or renamed. Their descriptions may still change.

    Attributes:
        slug: Slug of the built-in role.
    """

    status_code: ClassVar[int] = 409
    code: ClassVar[str] = "built_in_role"

    def __init__(self, slug: str) -> None:
        """Build the error for the built-in role ``slug``.

        Args:
            slug: Slug of the built-in role.
        """
        self.slug = slug
        super().__init__(f"The built-in role {slug} cannot be changed.")
