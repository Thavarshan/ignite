"""SQL database health check.

This module implements the SQL database health check.
"""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine


class SqlDatabaseHealth:
    """Check the database by running a trivial query on the engine.

    Attributes:
        engine: Shared async engine.
    """

    def __init__(self, engine: AsyncEngine) -> None:
        """Store the engine used for the check.

        Args:
            engine: Shared async engine.
        """
        self.engine: AsyncEngine = engine

    async def ping(self) -> None:
        """Run ``SELECT 1`` on a fresh connection.

        Raises:
            Exception: The database cannot be reached or does not answer.
        """
        async with self.engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
