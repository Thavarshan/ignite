"""Test double for MemoryRateLimiter.

This module implements the MemoryRateLimiter test double.
"""

from __future__ import annotations

from ignite.app.contracts.rate_limit import RateLimiter


class MemoryRateLimiter(RateLimiter):
    """Rate limiter counting hits in memory, without a window."""

    def __init__(self) -> None:
        """Start with no counters."""
        self.counts: dict[str, int] = {}

    async def hit(self, key: str, limit: int, window: float) -> bool:
        """Count a hit for ``key`` and report whether it is within ``limit``."""
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key] <= limit

    async def clear(self, key: str) -> None:
        """Forget the counter for ``key``."""
        self.counts.pop(key, None)
