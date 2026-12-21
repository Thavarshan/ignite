"""Duplicate thread slug exception.

This module implements the duplicate thread slug exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class ThreadSlugAlreadyTakenError(ApplicationError):
    """Raised when a thread slug is already in use.

    Attributes:
        slug: Slug already in use.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "thread_slug_already_taken"

    def __init__(self, slug: str) -> None:
        """Build the error for ``slug``.

        Args:
            slug: Slug already in use.
        """
        self.slug = slug
        super().__init__(f"The slug {slug} is already taken.")
