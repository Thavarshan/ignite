"""Cache invalidation shared by the services that change users.

This module implements the eviction of cached user snapshots.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from ignite.app.cache.keys import user_cache_key

if TYPE_CHECKING:
    from ignite.app.contracts.cache import Cache

logger = structlog.get_logger(__name__)


async def forget_user_snapshot(cache: Cache | None, user_id: int) -> None:
    """Evict the cached snapshot of the user with ``user_id``.

    Failures are logged and swallowed: the snapshot expires on its
    own TTL, so a broken cache must not fail mutations.

    Args:
        cache: Cache holding user snapshots, when configured.
        user_id: Identifier of the user to evict.
    """
    if cache is None:
        return
    try:
        await cache.delete(user_cache_key(user_id))
    except Exception as exc:
        logger.warning(
            "cache_invalidation_failed",
            user_id=user_id,
            exc_info=exc,
        )
