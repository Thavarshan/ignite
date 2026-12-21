"""Prometheus metrics for HTTP requests and queue jobs.

This module implements the metric definitions and their exposition format.
"""

from __future__ import annotations

from prometheus_client import Counter, Histogram, generate_latest

HTTP_REQUESTS = Counter(
    "http_requests_total",
    "HTTP requests by method, route and response status.",
    ["method", "route", "status"],
)
HTTP_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds by method and route.",
    ["method", "route"],
)
JOBS = Counter(
    "jobs_processed_total",
    "Queued jobs by queue, job and outcome.",
    ["queue", "job", "outcome"],
)


def render_metrics() -> bytes:
    """Render every registered metric in the Prometheus text format.

    Returns:
        The metrics in the Prometheus text exposition format.
    """
    return generate_latest()
