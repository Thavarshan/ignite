"""Database URL.

This module implements the database URL construction.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy.engine import URL

if TYPE_CHECKING:
    from collections.abc import Mapping


def build_database_url(connection: Mapping[str, Any]) -> str:
    """Build a SQLAlchemy URL from a connection configuration mapping.

    Args:
        connection: Database connection mapping.

    Returns:
        A SQLAlchemy URL from a connection configuration mapping.
    """
    return URL.create(
        drivername=str(connection["driver"]),
        username=str(connection["username"]),
        password=connection.get("password") or None,
        host=str(connection["host"]),
        port=int(connection["port"]),
        database=str(connection["database"]),
    ).render_as_string(hide_password=False)
