"""Test double for BrokenCache.

This module implements the BrokenCache test double.
"""

from __future__ import annotations

from ignite.app.contracts.cache import Cache


class BrokenCache(Cache):
    """Cache double whose every operation raises."""

    async def get(self, key: str) -> str | None:
        """Raise instead of returning a cached value."""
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

    async def delete(self, *keys: str) -> None:
        """Raise instead of deleting ``keys``."""
        message = f"cache unavailable for {keys}"
        raise RuntimeError(message)
