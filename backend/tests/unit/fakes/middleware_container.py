"""Test double for MiddlewareContainer.

This module implements the MiddlewareContainer test double.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ignite.app.contracts.rate_limit import RateLimiter
from ignite.app.repositories.rate_limit import SqlRateLimitRepository

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class MiddlewareContainer:
    """Container stub returning a single session."""

    def __init__(self, session: AsyncSession) -> None:
        """Store the session to return."""
        self.session = session

    async def get(self, dependency: type[Any]) -> Any:
        """Return the rate limiter for ``RateLimiter``, else the session."""
        if dependency is RateLimiter:
            return SqlRateLimitRepository(self.session)
        return self.session
