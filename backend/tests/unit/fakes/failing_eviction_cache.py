"""Test double for FailingEvictionCache.

This module implements the FailingEvictionCache test double.
"""

from ignite.app.cache.memory_cache import MemoryCache


class FailingEvictionCache(MemoryCache):
    """Cache double that accepts writes but fails every eviction."""

    async def delete(self, *keys: str) -> None:
        """Raise instead of evicting the given keys."""
        message = f"eviction failed for {keys}"
        raise RuntimeError(message)
