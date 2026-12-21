"""Error reporting to Sentry.

This module implements the optional error reporting used by the web process
and the queue worker.
"""

from __future__ import annotations

import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration


def configure_error_reporting(
    *,
    dsn: str,
    environment: str,
    traces_sample_rate: float,
) -> None:
    """Start reporting errors to Sentry when a DSN is configured.

    Errors are reported explicitly by the error handler and the worker, so
    the framework integrations are disabled to avoid reporting one failure
    twice.

    Args:
        dsn: Sentry DSN; reporting stays off when empty.
        environment: Environment label attached to every event.
        traces_sample_rate: Share of transactions sent as performance traces.
    """
    if not dsn:
        return
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        traces_sample_rate=traces_sample_rate,
        disabled_integrations=[FastApiIntegration, StarletteIntegration],
    )


def report_error(exc: BaseException) -> None:
    """Report ``exc`` to Sentry; does nothing when reporting is not configured.

    Args:
        exc: Error to report.
    """
    sentry_sdk.capture_exception(exc)
