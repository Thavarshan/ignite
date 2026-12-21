"""Request throttling dependencies.

This module implements the request throttling dependencies.
"""

import math

from fastapi import Request

from ignite.app.contracts.rate_limit import RateLimiter
from ignite.app.exceptions.too_many_requests_error import (
    TooManyRequestsError,
)
from ignite.app.support.repository import Config

WRITES = "writes"
INVITATIONS = "invitations"


async def throttle(request: Request) -> None:
    """Reject clients that exceed the configured request limit.

    The client address comes from the socket, or from ``X-Forwarded-For``
    when ``http.trust_proxy`` is enabled.

    Args:
        request: Incoming HTTP request.
    """
    config = request.app.state.config
    await _enforce(
        request, config, "http.throttle", client_address(request, config)
    )


async def throttle_writes(request: Request) -> None:
    """Reject users that change data too often.

    Declare it after ``authenticate`` so the limit is per user. Without an
    authenticated user it falls back to the client address.

    Args:
        request: Incoming HTTP request.
    """
    await _enforce_per_user(request, WRITES)


async def throttle_invitations(request: Request) -> None:
    """Reject users that send too many invitation emails.

    Declare it after ``authenticate`` so the limit is per user.

    Args:
        request: Incoming HTTP request.
    """
    await _enforce_per_user(request, INVITATIONS)


async def _enforce_per_user(request: Request, group: str) -> None:
    """Apply the ``group`` limit to the authenticated user or the client.

    Args:
        request: Incoming HTTP request.
        group: Name of the limit under ``http.throttle``.
    """
    config = request.app.state.config
    user_id = getattr(getattr(request.state, "user", None), "id", None)
    subject = (
        f"user:{user_id}"
        if user_id is not None
        else client_address(request, config)
    )
    await _enforce(request, config, f"http.throttle.{group}", subject, group)


async def _enforce(
    request: Request,
    config: Config,
    section: str,
    subject: str,
    group: str = "",
) -> None:
    """Record a hit for ``subject`` on this route and reject if over limit.

    Args:
        request: Incoming HTTP request.
        config: Application configuration.
        section: Configuration section holding the limit.
        subject: Who the limit applies to, such as an address or a user.
        group: Name that keeps the counters of one limit apart.
    """
    limiter: RateLimiter = await request.state.dishka_container.get(
        RateLimiter,
    )
    window = config.require_float(f"{section}.window_seconds")
    prefix = f"{group}:" if group else ""
    key = f"{prefix}{subject}:{request.method}:{_route(request)}"
    allowed = await limiter.hit(
        key,
        config.require_int(f"{section}.max_attempts"),
        window,
    )
    if not allowed:
        raise TooManyRequestsError(retry_after=math.ceil(window))


def _route(request: Request) -> str:
    """Return the matched route template, such as ``/v1/users/{username}``.

    Keying on the template keeps one counter per route, so changing an
    identifier in the URL neither avoids the limit nor creates new counters.

    Args:
        request: Incoming HTTP request.

    Returns:
        The route template, or the request path when no route matched.
    """
    route = request.scope.get("route")
    template = getattr(route, "path", None)
    return template if isinstance(template, str) else request.url.path


def client_address(request: Request, config: Config) -> str:
    """Return the address the request limit is applied to.

    Each trusted proxy appends the address it received the request from to
    ``X-Forwarded-For``, so only the entries added by trusted proxies can be
    believed: the client address is the one ``http.trusted_proxies`` places
    from the right. Anything to its left is controlled by the client.

    Args:
        request: Incoming HTTP request.
        config: Application configuration.

    Returns:
        The client address behind trusted proxies, otherwise the socket
        address.
    """
    client = request.client
    peer = client.host if client is not None else "unknown"
    if not config.get_bool("http.trust_proxy"):
        return peer
    hops = config.get_int("http.trusted_proxies", 1)
    forwarded = ",".join(request.headers.getlist("x-forwarded-for"))
    entries = [entry.strip() for entry in forwarded.split(",") if entry.strip()]
    if hops < 1 or len(entries) < hops:
        return peer
    return entries[-hops]
