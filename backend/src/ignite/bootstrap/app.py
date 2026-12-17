"""Application bootstrap.

Builds the production ASGI application: the foundation builder with the
versioned API, health endpoints, default middleware and exception handlers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.exceptions.error_handler import default_exception_handlers
from ignite.app.foundation import Application
from ignite.app.foundation.config_validator import ConfigValidator
from ignite.app.foundation.loader import load_config
from ignite.app.http.middleware import default_middleware
from ignite.bootstrap.container_factory import create_container
from ignite.routes import api_router

if TYPE_CHECKING:
    from fastapi import FastAPI


def create_app() -> FastAPI:
    """Create the ASGI application served by uvicorn.

    Returns:
        The ASGI application served by uvicorn.
    """
    config = load_config()
    ConfigValidator().require_app_key(config)
    return (
        Application.configure(create_container, config)
        .with_routing(api=api_router(), health=("/health", "/up"))
        .with_middleware(*default_middleware())
        .with_exceptions(default_exception_handlers())
        .create()
    )


__all__ = ["create_app"]
