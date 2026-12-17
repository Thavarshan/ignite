"""Cache implementations.

This module implements the available cache backends.
"""

from ignite.app.cache.memory_cache import MemoryCache
from ignite.app.cache.redis_cache import RedisCache

__all__ = ["MemoryCache", "RedisCache"]
