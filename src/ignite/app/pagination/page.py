"""Page value object for paginated collections.

This module implements the page of records returned by a list query.
"""

from __future__ import annotations

from dataclasses import dataclass

MAX_PAGE_LIMIT = 100


@dataclass(frozen=True, slots=True)
class Page:
    """A window of records within a collection.

    Attributes:
        limit: Maximum number of records to return.
        offset: Number of records to skip.
    """

    limit: int = MAX_PAGE_LIMIT
    offset: int = 0

    def __post_init__(self) -> None:
        """Reject windows outside the supported range.

        Raises:
            ValueError: When the limit or offset is out of range.
        """
        if not 1 <= self.limit <= MAX_PAGE_LIMIT:
            message = f"limit must be between 1 and {MAX_PAGE_LIMIT}."
            raise ValueError(message)
        if self.offset < 0:
            message = "offset must not be negative."
            raise ValueError(message)
