"""Test double for FakeRedisClient.

This module implements the FakeRedisClient test double.
"""

from __future__ import annotations


class FakeRedisClient:
    """Minimal async Redis double recording its commands."""

    def __init__(self) -> None:
        """Start with an empty in-memory store."""
        self.store: dict[str, str] = {}
        self.expiries: dict[str, int | None] = {}

    async def get(self, key: str) -> bytes | None:
        """Return the stored bytes for ``key``, if any."""
        value = self.store.get(key)
        return None if value is None else value.encode()

    async def set(
        self,
        key: str,
        value: str,
        ex: int | None = None,
    ) -> None:
        """Store ``value`` under ``key`` with its expiry."""
        self.store[key] = value
        self.expiries[key] = ex

    async def delete(self, *keys: str) -> None:
        """Remove every key from ``keys`` that exists."""
        for key in keys:
            self.store.pop(key, None)
