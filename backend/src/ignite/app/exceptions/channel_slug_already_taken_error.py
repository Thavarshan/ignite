"""Duplicate channel slug exception.

This module implements the duplicate channel slug exception.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class ChannelSlugAlreadyTakenError(ApplicationError):
    """Raised when a channel slug is already in use.

    Attributes:
        slug: Slug already in use.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "channel_slug_already_taken"

    def __init__(self, slug: str) -> None:
        """Build the error for ``slug``.

        Args:
            slug: Slug already in use.
        """
        self.slug = slug
        super().__init__(f"The slug {slug} is already taken.")
