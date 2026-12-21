"""Pagination query request.

This module implements the query parameters accepted by list endpoints.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from ignite.app.pagination.page import MAX_PAGE_LIMIT, Page


class PaginateRequest(BaseModel):
    """Query parameters selecting one page of a collection.

    Unknown query parameters are rejected, like unknown JSON fields.

    Attributes:
        limit: Maximum number of records to return.
        offset: Number of records to skip.
    """

    model_config = ConfigDict(extra="forbid")

    limit: Annotated[int, Field(ge=1, le=MAX_PAGE_LIMIT)] = MAX_PAGE_LIMIT
    offset: Annotated[int, Field(ge=0)] = 0

    def page(self) -> Page:
        """Return the page selected by these parameters.

        Returns:
            The page selected by these parameters.
        """
        return Page(limit=self.limit, offset=self.offset)
