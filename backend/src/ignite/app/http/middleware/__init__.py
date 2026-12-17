"""HTTP middleware.

This module implements the HTTP middleware.
"""

from ignite.app.http.middleware.cors import CorsMiddleware
from ignite.app.http.middleware.force_json import ForceJsonMiddleware
from ignite.app.http.middleware.kernel import (
    MiddlewareClass,
    default_middleware,
)
from ignite.app.http.middleware.profiling import ProfilingMiddleware
from ignite.app.http.middleware.request_log import RequestLogMiddleware

__all__ = [
    "CorsMiddleware",
    "ForceJsonMiddleware",
    "MiddlewareClass",
    "ProfilingMiddleware",
    "RequestLogMiddleware",
    "default_middleware",
]
