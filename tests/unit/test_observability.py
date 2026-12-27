"""Tests for metrics, error reporting and tracing."""

from collections.abc import Callable
from typing import Any

import pytest
import sentry_sdk
from fastapi.testclient import TestClient
from opentelemetry import trace

from ignite.app.foundation import Application
from ignite.app.http.middleware.metrics import MetricsMiddleware
from ignite.app.observability import error_reporting, tracing
from ignite.app.support.repository import Config
from ignite.bootstrap.container_factory import create_container
from tests.unit.fakes.builders import build_yaml_config


def observability_config(**overrides: Any) -> Config:
    """Build the YAML configuration with observability overridden for tests."""
    observability: dict[str, Any] = {
        "metrics": {"enabled": True},
        "errors": {"dsn": "", "traces_sample_rate": 0.0},
        "tracing": {"enabled": False, "service_name": "ignite", "endpoint": ""},
        **overrides,
    }
    return build_yaml_config(observability=observability)


def record_sentry_init(calls: list[dict[str, Any]]) -> Callable[..., None]:
    """Return a stand-in for ``sentry_sdk.init`` that records its options."""

    def init(**options: Any) -> None:
        calls.append(options)

    return init


def test_metrics_endpoint_counts_requests_by_route_template() -> None:
    """Expose request counters labelled with the matched route template."""
    app = (
        Application.configure(create_container, observability_config())
        .with_routing(api=None, health=None)
        .with_middleware((MetricsMiddleware,))
        .create()
    )

    with TestClient(app) as client:
        client.get("/metrics")
        response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert (
        'http_requests_total{method="GET",route="/metrics",status="200"}'
        in (response.text)
    )
    assert "http_request_duration_seconds_bucket" in response.text


def test_metrics_endpoint_can_be_disabled() -> None:
    """Leave the metrics path unrouted when metrics are disabled."""
    config = observability_config(metrics={"enabled": False})
    app = (
        Application.configure(create_container, config)
        .with_routing(api=None, health=None)
        .create()
    )

    with TestClient(app) as client:
        response = client.get("/metrics")

    assert response.status_code == 404


def test_error_reporting_stays_off_without_a_dsn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Do not initialize Sentry when no DSN is configured."""
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(sentry_sdk, "init", record_sentry_init(calls))

    error_reporting.configure_error_reporting(
        dsn="",
        environment="production",
        traces_sample_rate=0.0,
    )

    assert calls == []


def test_error_reporting_initializes_sentry_with_a_dsn(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Initialize Sentry with the DSN, environment and sample rate."""
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(sentry_sdk, "init", record_sentry_init(calls))
    error_reporting.configure_error_reporting(
        dsn="https://key@example.invalid/1",
        environment="production",
        traces_sample_rate=0.25,
    )

    assert calls[0]["dsn"] == "https://key@example.invalid/1"
    assert calls[0]["environment"] == "production"
    assert calls[0]["traces_sample_rate"] == 0.25


def test_tracing_is_not_installed_when_disabled() -> None:
    """Keep the global tracer provider untouched when tracing is disabled."""
    before = trace.get_tracer_provider()

    tracing.configure_tracing(enabled=False, service_name="ignite", endpoint="")

    assert trace.get_tracer_provider() is before
