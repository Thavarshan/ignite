"""Unit tests for cache backends and cache integrations."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest

from ignite.app.ai.factories.langchain_chat_model_factory import (
    LangChainChatModelFactory,
)
from ignite.app.ai.models.cached_chat_model import CachedChatModel
from ignite.app.ai.models.model_catalog import ModelCatalog
from ignite.app.cache.drivers import MemoryCache, RedisCache
from ignite.app.exceptions.invalid_token_error import InvalidTokenError
from ignite.app.providers.cache import CacheServiceProvider
from ignite.app.support.repository import Config
from tests.unit.fakes import (
    RecordingDispatcher,
    build_auth_service,
    build_user_service,
)
from tests.unit.fakes.broken_cache import BrokenCache
from tests.unit.fakes.counting_model import CountingModel
from tests.unit.fakes.fake_redis_client import FakeRedisClient

if TYPE_CHECKING:
    from redis.asyncio import Redis
    from sqlalchemy.ext.asyncio import AsyncSession


async def test_memory_cache_roundtrip_and_delete() -> None:
    """Store, read, and delete values in the memory cache."""
    cache = MemoryCache()

    await cache.set("key", "value")
    assert await cache.get("key") == "value"

    await cache.delete("key")
    assert await cache.get("key") is None


async def test_memory_cache_expires_entries_by_ttl() -> None:
    """Drop entries once their TTL has elapsed."""
    now = [100.0]
    cache = MemoryCache(clock=lambda: now[0])

    await cache.set("key", "value", ttl=10)
    now[0] = 109.0
    assert await cache.get("key") == "value"

    now[0] = 111.0
    assert await cache.get("key") is None


async def test_memory_cache_keeps_entries_without_ttl() -> None:
    """Keep entries without a TTL indefinitely."""
    now = [0.0]
    cache = MemoryCache(clock=lambda: now[0])

    await cache.set("key", "value")
    now[0] = 1_000_000.0

    assert await cache.get("key") == "value"


async def test_redis_cache_prefixes_keys_and_decodes() -> None:
    """Namespace keys and decode byte responses from Redis."""
    client = FakeRedisClient()
    cache = RedisCache(cast("Redis", client), prefix="test")

    await cache.set("key", "value", ttl=30)
    raw = await client.get("test:key")

    assert raw == b"value"
    assert client.expiries["test:key"] == 30
    assert await cache.get("key") == "value"

    await cache.delete("key")
    assert client.store == {}


async def test_cached_chat_model_serves_repeated_prompts() -> None:
    """Complete repeated prompts from the cache only once."""
    inner = CountingModel()
    model = CachedChatModel(inner, MemoryCache(), "gpt-4o-mini")

    assert await model.complete("hello") == "response:hello"
    assert await model.complete("hello") == "response:hello"
    assert await model.complete("other") == "response:other"
    assert inner.prompts == ["hello", "other"]


async def test_cached_chat_model_fails_open_without_cache() -> None:
    """Fall back to the inner model when the cache is broken."""
    inner = CountingModel()
    model = CachedChatModel(inner, BrokenCache(), "gpt-4o-mini")

    assert await model.complete("hello") == "response:hello"
    assert inner.prompts == ["hello"]


def test_factory_wraps_models_when_cache_configured() -> None:
    """Wrap created models in the caching decorator."""
    config = Config(
        {
            "ai": {
                "openai": {
                    "api_key": "test-key",
                    "base_url": "https://api.openai.com/v1",
                    "temperature": 0,
                },
            },
            "models": {
                "default": "gpt-4o-mini",
                "catalog": [
                    {"id": "gpt-4o-mini", "provider": "openai"},
                ],
            },
        },
    )
    factory = LangChainChatModelFactory(
        config,
        ModelCatalog(config),
        cache=MemoryCache(),
    )

    assert isinstance(factory.create(owner=1), CachedChatModel)


async def test_cache_provider_selects_memory() -> None:
    """Provide the memory backend when configured."""
    provider = CacheServiceProvider()
    config = Config({"cache": {"default": "memory", "prefix": "ignite"}})
    agen = provider.cache(config)

    cache = await anext(agen)
    try:
        assert isinstance(cache, MemoryCache)
    finally:
        await agen.aclose()


async def test_cache_provider_selects_redis() -> None:
    """Provide the Redis backend when configured."""
    provider = CacheServiceProvider()
    config = Config(
        {
            "cache": {
                "default": "redis",
                "prefix": "ignite",
                "redis": {"url": "redis://127.0.0.1:6379/0"},
            },
        },
    )
    agen = provider.cache(config)

    cache = await anext(agen)
    try:
        assert isinstance(cache, RedisCache)
    finally:
        await agen.aclose()


async def test_user_resolution_is_cached(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Resolve a token's user from cache after the first lookup."""
    cache = MemoryCache()
    auth = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    result = await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    first = await auth.user_from_token(result.token)
    second = await auth.user_from_token(result.token)

    assert first.id == second.id == result.user.id
    assert await cache.get(f"user:{result.user.id}") is not None


async def test_user_resolution_fails_open_without_cache_backend(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Resolve users from the database when the cache is broken."""
    auth = build_auth_service(
        session,
        jwt_config,
        dispatcher,
        cache=BrokenCache(),
    )
    result = await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    user = await auth.user_from_token(result.token)

    assert user.id == result.user.id


async def test_malformed_cached_snapshot_falls_back_to_database(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Ignore a malformed cached snapshot and load the user."""
    cache = MemoryCache()
    auth = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    result = await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    await cache.set(f"user:{result.user.id}", "not-json")

    user = await auth.user_from_token(result.token)

    assert user.id == result.user.id
    assert user.email == "ada@example.com"


async def test_user_update_invalidates_cached_snapshot(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Drop the cached snapshot when the user changes."""
    cache = MemoryCache()
    auth = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    users = build_user_service(session, dispatcher, cache=cache)
    result = await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    await auth.user_from_token(result.token)

    updated = await users.update(result.user.id, name="Grace")
    resolved = await auth.user_from_token(result.token)

    assert updated.name == "Grace"
    assert resolved.name == "Grace"


async def test_revoked_tokens_are_rejected_after_caching(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a cached user's token once tokens are revoked."""
    cache = MemoryCache()
    auth = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    result = await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    user = await auth.user_from_token(result.token)

    await auth.logout(user)

    with pytest.raises(InvalidTokenError):
        await auth.user_from_token(result.token)
