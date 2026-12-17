"""Request metrics middleware.

This module implements the middleware recording HTTP request metrics.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.routing import Match

from ignite.app.observability.metrics import HTTP_DURATION, HTTP_REQUESTS

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from starlette.requests import Request
    from starlette.responses import Response


class MetricsMiddleware(BaseHTTPMiddleware):
    """Count and time every request by method, route and status.

    Routes are labelled with their path template, such as
    ``/v1/users/{user_id}``, so the label cardinality stays bounded.
    """

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Record the request once its response has been produced.

        Args:
            request: Incoming HTTP request.
            call_next: Next middleware in the chain.

        Returns:
            The response produced for the request.
        """
        route = self._route_template(request)
        started = time.perf_counter()
        response = await call_next(request)
        HTTP_REQUESTS.labels(
            method=request.method,
            route=route,
            status=str(response.status_code),
        ).inc()
        HTTP_DURATION.labels(method=request.method, route=route).observe(
            time.perf_counter() - started,
        )
        return response

    @staticmethod
    def _route_template(request: Request) -> str:
        """Return the path template of the route matching ``request``.

        Args:
            request: Incoming HTTP request.

        Returns:
            The matching route's path template, or ``unmatched``.
        """
        for route in request.app.routes:
            match, _ = route.matches(request.scope)
            if match == Match.FULL:
                return str(getattr(route, "path", "unmatched"))
        return "unmatched"
