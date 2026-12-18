"""Database health contract.

This module implements the database health contract.
"""

from typing import Protocol


class DatabaseHealth(Protocol):
    """Check that the database accepts queries.

    The check raises when the database is unavailable.
    """

    async def ping(self) -> None:
        """Run a trivial query against the database.

        Raises:
            Exception: The database cannot be reached or does not answer.
        """
        ...
