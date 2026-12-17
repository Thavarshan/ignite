"""Metrics controller.

This module implements the metrics controller.
"""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST
from starlette.responses import Response

from ignite.app.http.controllers.controller import Controller
from ignite.app.observability.metrics import render_metrics


class MetricsController(Controller):
    """Expose the Prometheus metrics for scraping.

    The endpoint is not authenticated; restrict it at the reverse proxy.
    """

    async def show(self) -> Response:
        """Render every registered metric in the Prometheus text format.

        Returns:
            The metrics in the Prometheus text format.
        """
        return Response(
            content=render_metrics(), media_type=CONTENT_TYPE_LATEST
        )
