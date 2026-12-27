"""Cache-aware chat model decorator.

This module implements the cache-aware chat model used by
the factory to serve repeated prompts without a model call.
"""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING

import structlog

from ignite.app.ai.safety import AiSafety
from ignite.app.contracts.chat_model import ChatModel

if TYPE_CHECKING:
    from ignite.app.contracts.cache import Cache

logger = structlog.get_logger(__name__)


class CachedChatModel(ChatModel):
    """Serve exact-match prompt responses from the cache.

    Attributes:
        _inner: Chat model invoked on cache misses.
        _cache: Cache storing serialized responses.
        _namespace: Owner, model and settings included in cache keys.
        _ttl: Lifetime of cached responses in seconds.
    """

    def __init__(
        self,
        inner: ChatModel,
        cache: Cache,
        namespace: str,
        ttl: int = 3600,
        safety: AiSafety | None = None,
    ) -> None:
        """Store the wrapped model, cache, namespace and TTL.

        Args:
            inner: Chat model invoked on cache misses.
            cache: Cache storing serialized responses.
            namespace: Owner, model and settings included in cache keys.
            ttl: Lifetime of cached responses in seconds.
            safety: Safety limits and redaction controls.
        """
        self._inner = inner
        self._cache = cache
        self._namespace = namespace
        self._ttl = ttl
        self._safety = safety or AiSafety()

    async def complete(self, prompt: str) -> str:
        """Return the cached response or complete ``prompt``.

        Args:
            prompt: Prompt text sent to the model.

        Returns:
            The model's response to ``prompt``, from the cache
            when an identical prompt was completed before.
        """
        safe_prompt = self._safety.prepare_input(prompt)
        key = self._key(safe_prompt)
        cached = await self._read(key)
        if cached is not None:
            return self._safety.prepare_output(cached)
        response = self._safety.prepare_output(
            await self._inner.complete(safe_prompt),
        )
        await self._write(key, response)
        return response

    def _key(self, prompt: str) -> str:
        """Return the cache key for ``prompt`` on this model.

        Args:
            prompt: Prompt text sent to the model.

        Returns:
            A key namespaced by owner, model and settings, so completions
            never leak across users, models or configurations.
        """
        digest = hashlib.sha256(prompt.encode()).hexdigest()
        return f"chat:{self._namespace}:{digest}"

    async def _read(self, key: str) -> str | None:
        """Return the cached response for ``key``, if readable.

        Args:
            key: Cache key for the prompt.

        Returns:
            The cached response, or ``None`` on a miss or when
            the cache is unavailable (fail open to the model).
        """
        try:
            return await self._cache.get(key)
        except Exception as exc:
            logger.warning(
                "chat_cache_read_failed",
                error_type=type(exc).__name__,
            )
            return None

    async def _write(self, key: str, response: str) -> None:
        """Store ``response`` under ``key`` for later prompts.

        Args:
            key: Cache key for the prompt.
            response: Model response to store.
        """
        try:
            await self._cache.set(key, response, ttl=self._ttl)
        except Exception as exc:
            logger.warning(
                "chat_cache_write_failed",
                error_type=type(exc).__name__,
            )
