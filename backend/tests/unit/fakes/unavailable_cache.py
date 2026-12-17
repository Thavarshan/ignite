"""Test double for UnavailableCache.

This module implements the UnavailableCache test double.
"""

from ignite.app.cache.memory_cache import MemoryCache


class UnavailableCache(MemoryCache):
    """Cache double whose every operation raises."""

    async def get(self, key: str) -> str | None:
        """Raise instead of reading ``key``."""
        message = f"cache unavailable for {key}"
        raise RuntimeError(message)

    async def set(
        self,
        key: str,
        value: str,
        ttl: int | None = None,
    ) -> None:
        """Raise instead of storing ``value``."""
        message = f"cache unavailable for {key}"
        raise RuntimeError(message)
