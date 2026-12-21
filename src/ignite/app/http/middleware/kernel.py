"""HTTP middleware kernel.

This module implements the global middleware stack.
"""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware

from ignite.app.http.middleware.cors import CorsMiddleware
from ignite.app.http.middleware.force_json import ForceJsonMiddleware
from ignite.app.http.middleware.metrics import MetricsMiddleware
from ignite.app.http.middleware.profiling import ProfilingMiddleware
from ignite.app.http.middleware.request_log import RequestLogMiddleware
from ignite.app.http.middleware.security import SecurityHeadersMiddleware

MiddlewareClass = type[BaseHTTPMiddleware] | type[CorsMiddleware]


def default_middleware() -> tuple[MiddlewareClass, ...]:
    """Return the global middleware stack, outermost last.

    Authentication and throttling are route middleware instead: routes
    declare them with ``.middleware(authenticate, throttle)``, mirroring
    Laravel's per-route middleware.
    """
    return (
        ForceJsonMiddleware,
        RequestLogMiddleware,
        ProfilingMiddleware,
        CorsMiddleware,
        MetricsMiddleware,
        SecurityHeadersMiddleware,
    )
