"""Dependency injection container.

This module implements the application container factory.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dishka import AsyncContainer, make_async_container
from dishka.integrations.fastapi import FastapiProvider

from ignite.app.foundation.config_validator import ConfigValidator
from ignite.app.foundation.loader import load_config
from ignite.app.observability.error_reporting import configure_error_reporting
from ignite.app.observability.tracing import configure_tracing
from ignite.app.providers.logging import LoggingServiceProvider
from ignite.app.support.repository import Config
from ignite.bootstrap.providers import PROVIDERS

if TYPE_CHECKING:
    from dishka import Provider


def create_container(
    *providers: Provider,
    config: Config | None = None,
) -> AsyncContainer:
    """Build the application's Dishka container.

    The configuration is supplied to the container as context, so every
    provider receives the same object that logging and the app were built
    with.

    Args:
        providers: Provider instances to register.
        config: Application configuration; the loaded YAML when omitted.

    Returns:
        The application's Dishka container.
    """
    resolved = config if config is not None else load_config()
    ConfigValidator().validate(resolved)
    LoggingServiceProvider.configure(resolved)
    configure_error_reporting(
        dsn=resolved.get_str("observability.errors.dsn"),
        environment=resolved.require_str("app.env"),
        traces_sample_rate=resolved.get_float(
            "observability.errors.traces_sample_rate",
        ),
    )
    configure_tracing(
        enabled=resolved.get_bool("observability.tracing.enabled"),
        service_name=resolved.require_str("observability.tracing.service_name"),
        endpoint=resolved.get_str("observability.tracing.endpoint"),
    )
    return make_async_container(
        *(provider() for provider in PROVIDERS),
        *providers,
        FastapiProvider(),
        context={Config: resolved},
    )
