"""Cache service provider.

This module implements the cache service provider.
"""

from collections.abc import AsyncGenerator
from typing import Any

from dishka import Provider, Scope
from redis.asyncio import Redis

from ignite.app.cache.memory_cache import MemoryCache
from ignite.app.cache.redis_cache import RedisCache
from ignite.app.contracts.cache import Cache
from ignite.app.exceptions.invalid_config_error import InvalidConfigError
from ignite.app.support.repository import Config


class CacheServiceProvider(Provider):
    """Bind the configured cache backend.

    The configured cache backend is bound.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(self.cache, scope=Scope.APP)

    async def cache(
        self,
        config: Config,
    ) -> AsyncGenerator[Cache, None]:
        """Provide the configured cache backend.

        Args:
            config: Application configuration.

        Yields:
            The configured cache backend, closed on shutdown.
        """
        prefix = config.require_str("cache.prefix")
        driver = config.require_str("cache.default").lower()
        if driver == "memory":
            yield MemoryCache()
            return
        if driver != "redis":
            message = f"{driver!r} is not one of: memory, redis."
            raise InvalidConfigError(key="cache.default", reason=message)

        # redis-py's ``from_url`` keyword arguments are untyped, so the class is
        # referenced through ``Any``; the client is declared as ``Redis``.
        redis_class: Any = Redis
        client: Redis = redis_class.from_url(
            config.require_str("cache.redis.url"),
            decode_responses=True,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
        )
        try:
            yield RedisCache(client, prefix=prefix)
        finally:
            await client.aclose()
