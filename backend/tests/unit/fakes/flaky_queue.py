"""Test double for FlakyQueue.

This module implements the FlakyQueue test double.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ignite.app.queue.database_queue import DatabaseQueue

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncEngine


class FlakyQueue(DatabaseQueue):
    """Queue whose first reservation fails, as during a database outage."""

    def __init__(self, engine: AsyncEngine) -> None:
        """Start with the first reservation scheduled to fail."""
        super().__init__(engine)
        self.failures = 1

    async def reserve(
        self,
        *,
        queues: Sequence[str] | None = None,
        worker: str,
    ) -> Any:
        """Fail once, then reserve normally."""
        if self.failures:
            self.failures -= 1
            message = "database unavailable"
            raise RuntimeError(message)
        return await super().reserve(queues=queues, worker=worker)
