"""Query helper applying a page window to a statement.

This module implements applying a page window to a SQL statement.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sqlalchemy import Select

    from ignite.app.pagination.page import Page


def paginate(statement: Select[Any], page: Page | None) -> Select[Any]:
    """Return ``statement`` limited to ``page`` when a page is given.

    Args:
        statement: Statement to restrict.
        page: Window to apply, or ``None`` to return every row.

    Returns:
        The statement with the window applied.
    """
    if page is None:
        return statement
    return statement.limit(page.limit).offset(page.offset)
