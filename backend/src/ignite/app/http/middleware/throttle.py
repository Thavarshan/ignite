"""Request throttling dependency.

This module implements the request throttling dependency.
"""

import math

from fastapi import Request

from ignite.app.contracts.rate_limit import RateLimiter
from ignite.app.exceptions.too_many_requests_error import (
    TooManyRequestsError,
)
from ignite.app.support.repository import Config


async def throttle(request: Request) -> None:
    """Reject clients that exceed the configured request limit.

    The client address comes from the socket, or from the first
    ``X-Forwarded-For`` entry when ``http.trust_proxy`` is enabled.

    Args:
        request: Incoming HTTP request.
    """
    config = request.app.state.config
    limiter: RateLimiter = await request.state.dishka_container.get(
        RateLimiter,
    )
    window = config.require_float("http.throttle.window_seconds")
    address = _client_address(request, config)
    key = f"{address}:{request.method}:{request.url.path}"
    allowed = await limiter.hit(
        key,
        config.require_int("http.throttle.max_attempts"),
        window,
    )
    if not allowed:
        raise TooManyRequestsError(retry_after=math.ceil(window))


def _client_address(request: Request, config: Config) -> str:
    """Return the address the request limit is applied to.

    Args:
        request: Incoming HTTP request.
        config: Application configuration.

    Returns:
        The forwarded client address when proxies are trusted, otherwise
        the socket address.
    """
    if config.get_bool("http.trust_proxy"):
        forwarded = request.headers.get("x-forwarded-for", "")
        first = forwarded.split(",", 1)[0].strip()
        if first:
            return first
    client = request.client
    return client.host if client is not None else "unknown"
