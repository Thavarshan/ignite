"""Tests for application bootstrap."""

from __future__ import annotations

import asyncio
import threading
from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request

from ignite.app.foundation import Application
from ignite.app.foundation.loader import load_config
from ignite.app.http.controllers.health import HealthController
from ignite.app.queue.worker import QueueWorker
from ignite.app.support.repository import Config
from ignite.bootstrap import create_container
from ignite.bootstrap.app import create_app
from ignite.bootstrap.providers import PROVIDERS
from tests.unit.fakes.bootstrap_container import BootstrapContainer
from tests.unit.fakes.bootstrap_engine import BootstrapEngine

if TYPE_CHECKING:
    from fastapi import FastAPI


def health_request(engine: BootstrapEngine) -> Request:
    """Build a health request bound to a fake container."""
    app = SimpleNamespace(
        state=SimpleNamespace(container=BootstrapContainer(engine)),
    )
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/health",
            "headers": [],
            "app": app,
        },
    )


async def test_health_check() -> None:
    """Report healthy when the database answers."""
    assert await HealthController().check(
        health_request(BootstrapEngine()),
    ) == {"status": "ok"}


async def test_health_check_reports_unavailable_database() -> None:
    """Report unavailable when the database cannot be reached."""
    with pytest.raises(HTTPException) as raised:
        await HealthController().check(
            health_request(BootstrapEngine(fail=True)),
        )

    assert raised.value.status_code == 503


def test_lifespan_runs_configured_queue_worker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Start the configured queues and stop the worker before closing DI."""
    calls: dict[str, object] = {}
    started = threading.Event()
    stopped = threading.Event()
    monkeypatch.setenv("QUEUE_WORKERS_IN_WEB", "true")
    monkeypatch.setenv("QUEUE_CONCURRENCY", "1")
    load_config.cache_clear()

    async def work(
        _worker: QueueWorker,
        *,
        queues: tuple[str, ...],
        concurrency: int,
        once: bool = False,
    ) -> None:
        del once
        calls["queues"] = queues
        calls["concurrency"] = concurrency
        started.set()
        try:
            await asyncio.Future()
        finally:
            stopped.set()

    monkeypatch.setattr(QueueWorker, "work", work)
    try:
        app = create_app()
        with TestClient(app):
            assert started.wait(timeout=2)

        assert calls["queues"] == ("default", "mail", "ai")
        assert calls["concurrency"] == 1
        assert stopped.is_set()
    finally:
        load_config.cache_clear()


def test_configure_accepts_custom_config() -> None:
    """Use a supplied configuration repository."""
    config = Config({"app": {"name": "Custom"}})

    application = Application.configure(create_container, config)

    assert application.config is config


def test_configure_loads_default_config() -> None:
    """Load the YAML configuration when none is supplied."""
    application = Application.configure(create_container)

    assert application.config.get("app.name") == "Ignite"


def test_builder_methods_are_fluent() -> None:
    """Return the builder from every configuration method."""
    application = Application.configure(create_container)

    assert application.with_providers() is application
    assert application.with_routing() is application
    assert application.with_middleware(()) is application
    assert application.with_exceptions({}) is application


def test_create_without_routes_or_health() -> None:
    """Build an application with no routers and no health route."""
    app = (
        Application.configure(create_container)
        .with_routing(api=None, health=None)
        .create()
    )

    paths = {getattr(route, "path", None) for route in app.routes}
    assert "/up" not in paths
    asyncio.run(app.state.container.close())


def test_with_routing_accepts_a_single_health_path() -> None:
    """Accept one health path as a convenience."""
    app = (
        Application.configure(create_container)
        .with_routing(api=None, health="/health")
        .create()
    )

    paths = {getattr(route, "path", None) for route in app.routes}
    assert "/health" in paths
    asyncio.run(app.state.container.close())


def test_create_app_serves_health_checks(application: FastAPI) -> None:
    """Serve both health endpoints with database readiness."""
    with TestClient(application) as client:
        responses = [client.get("/health"), client.get("/up")]

    assert all(response.status_code == 200 for response in responses)
    assert all(response.json() == {"status": "ok"} for response in responses)


def test_create_app_exposes_api_routes() -> None:
    """Expose the versioned API in the OpenAPI document."""
    app = create_app()

    paths = app.openapi()["paths"]

    assert app.openapi()["info"]["version"] == "0.3.0"
    assert "/v1/login" in paths
    assert "/v1/models" in paths
    assert "/v1/users" in paths


async def test_create_container_resolves_config() -> None:
    """Build a container that can resolve application services."""
    container = create_container()
    try:
        async with container() as request:
            config = await request.get(Config)
            assert config.get("app.name") == "Ignite"
    finally:
        await container.close()


def test_providers_are_registered() -> None:
    """Register every application provider."""
    names = {provider.__name__ for provider in PROVIDERS}

    assert names == {
        "AiServiceProvider",
        "AppServiceProvider",
        "AuthServiceProvider",
        "BroadcastingServiceProvider",
        "CacheServiceProvider",
        "DatabaseServiceProvider",
        "EventServiceProvider",
        "FilesystemServiceProvider",
        "LoggingServiceProvider",
        "MailServiceProvider",
        "NotificationServiceProvider",
        "PolicyServiceProvider",
        "QueueServiceProvider",
    }


async def test_container_resolves_the_configuration_it_was_built_with() -> None:
    """Give every provider the configuration passed to the container."""
    custom = Config(
        {
            "app": {"name": "Custom", "env": "production"},
            "logging": {"level": "INFO", "json": False},
            "cache": {"default": "memory"},
            "mail": {"default": "log"},
            "auth": {"default": "api", "guards": {"api": {}}},
            "database": {
                "default": "postgres",
                "connections": {"postgres": {}},
            },
            "observability": {
                "errors": {"dsn": "", "traces_sample_rate": 0.0},
                "tracing": {
                    "enabled": False,
                    "service_name": "ignite",
                    "endpoint": "",
                },
            },
        },
    )

    container = create_container(config=custom)
    try:
        async with container() as request_container:
            assert await request_container.get(Config) is custom
    finally:
        await container.close()
