"""Application builder.

This module implements the fluent application builder, which assembles the
FastAPI application from providers, routers, middleware and exception
handlers.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from dishka.integrations.fastapi import setup_dishka
from fastapi import APIRouter, FastAPI, HTTPException, Request
from starlette.staticfiles import StaticFiles

from ignite import __version__
from ignite.app.foundation.loader import load_config
from ignite.app.http.controllers.health import HealthController
from ignite.app.http.controllers.metrics import MetricsController
from ignite.app.http.frontend import (
    Frontend,
    resolve_frontend,
    spa_response,
)
from ignite.app.http.middleware.defer_api_response import (
    DeferApiResponseMiddleware,
)
from ignite.app.http.openapi import configure_openapi
from ignite.app.observability.tracing import instrument_app
from ignite.app.queue.worker import QueueWorker
from ignite.app.support.garbage import collect_garbage, configure_garbage

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Awaitable, Callable, Sequence

    from dishka import AsyncContainer, Provider
    from starlette.responses import Response

    from ignite.app.http.middleware import MiddlewareClass
    from ignite.app.support.repository import Config

    ExceptionHandler = Callable[[Request, Any], Awaitable[Response]]
    ContainerFactory = Callable[..., AsyncContainer]


class Application:
    """Fluent builder for the FastAPI application.

    Attributes:
        config: Application configuration.
    """

    def __init__(
        self,
        config: Config,
        container_factory: ContainerFactory,
    ) -> None:
        """Create a builder for ``config``.

        Args:
            config: Application configuration.
            container_factory: Builds the Dishka container from providers
                and configuration.
        """
        self.config = config
        self._container_factory = container_factory
        self._providers: list[Provider] = []
        self._middleware: list[MiddlewareClass] = []
        self._exception_handlers: dict[
            int | type[Exception],
            ExceptionHandler,
        ] = {}
        self._routers: list[APIRouter] = []
        self._health: list[str] = []

    @classmethod
    def configure(
        cls,
        container_factory: ContainerFactory,
        config: Config | None = None,
    ) -> Application:
        """Create an application builder, loading config by default.

        Args:
            container_factory: Builds the Dishka container from providers
                and configuration.
            config: Application configuration; the loaded YAML when omitted.

        Returns:
            An application builder for the resolved configuration.
        """
        resolved = config if config is not None else load_config()
        return cls(resolved, container_factory)

    def with_providers(self, *providers: Provider) -> Application:
        """Register additional Dishka providers.

        Args:
            providers: Provider instances to register.

        Returns:
            The same builder, for chaining.
        """
        self._providers.extend(providers)
        return self

    def with_routing(
        self,
        *,
        api: APIRouter | None = None,
        health: str | Sequence[str] | None = ("/health", "/up"),
    ) -> Application:
        """Register the API router and the health endpoint paths.

        Args:
            api: API router to mount; nothing is mounted when omitted.
            health: Health endpoint path or paths; ``None`` disables them.

        Returns:
            The same builder, for chaining.
        """
        if api is not None:
            self._routers.append(api)
        if health is None:
            self._health = []
        elif isinstance(health, str):
            self._health = [health]
        else:
            self._health = list(health)
        return self

    def with_middleware(
        self,
        middleware: Sequence[MiddlewareClass],
    ) -> Application:
        """Register global HTTP middleware.

        Args:
            middleware: Ordered middleware classes to add to the application.

        Returns:
            The same builder, for chaining.
        """
        self._middleware.extend(middleware)
        return self

    def with_exceptions(
        self,
        handlers: dict[int | type[Exception], ExceptionHandler],
    ) -> Application:
        """Merge exception handlers into the application.

        Args:
            handlers: Handlers keyed by status code or exception type.

        Returns:
            The same builder, for chaining.
        """
        self._exception_handlers.update(handlers)
        return self

    def create(self) -> FastAPI:
        """Build the FastAPI application and its Dishka container.

        Returns:
            The configured FastAPI application.
        """
        container = self._container_factory(
            *self._providers,
            config=self.config,
        )
        app = FastAPI(
            title=self.config.require_str("app.name"),
            version=__version__,
            debug=self.config.get_bool("app.debug"),
            lifespan=self._lifespan,
        )
        for router in self._routers:
            app.include_router(router)
        for path in self._health:
            app.add_api_route(
                path,
                HealthController().check,
                methods=["GET"],
                tags=["health"],
            )
        for middleware in self._middleware:
            app.add_middleware(middleware)
        for exception, handler in self._exception_handlers.items():
            app.add_exception_handler(exception, handler)

        app.state.container = container
        app.state.config = self.config
        frontend = resolve_frontend(self.config)
        app.state.frontend = frontend
        if self.config.get_bool("observability.metrics.enabled"):
            app.add_api_route(
                "/metrics",
                MetricsController().show,
                methods=["GET"],
                include_in_schema=False,
            )
        self._add_frontend(app, frontend)
        instrument_app(
            app,
            enabled=self.config.get_bool("observability.tracing.enabled"),
        )
        setup_dishka(container, app)
        app.add_middleware(DeferApiResponseMiddleware)
        configure_openapi(app)
        configure_garbage(self.config)
        return app

    @staticmethod
    def _add_frontend(app: FastAPI, frontend: Frontend) -> None:
        """Serve the built SPA and its hashed assets when enabled.

        Args:
            app: Application receiving the frontend routes.
            frontend: Resolved frontend settings.
        """
        if not frontend.enabled:
            return
        if frontend.assets_dir.is_dir():
            app.mount(
                "/assets",
                StaticFiles(directory=frontend.assets_dir),
                name="assets",
            )

        def spa_endpoint(request: Request) -> Response:
            """Serve a built file or the SPA index, or raise 404.

            Args:
                request: Incoming browser request.

            Returns:
                The built file or SPA index response.

            Raises:
                HTTPException: When no built file or index exists.
            """
            response = spa_response(request, frontend)
            if response is None:
                raise HTTPException(status_code=404)
            return response

        app.add_api_route(
            "/{path:path}",
            spa_endpoint,
            methods=["GET", "HEAD"],
            include_in_schema=False,
        )

    @staticmethod
    @asynccontextmanager
    async def _lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        """Run optional in-process queue workers and close the container.

        Args:
            app: Application whose container is closed.

        Yields:
            Control to the running application.
        """
        container: AsyncContainer = app.state.container
        worker_task: asyncio.Task[None] | None = None
        config = app.state.config
        if config.get_bool("queue.run_in_web_process"):
            worker = await container.get(QueueWorker)
            queues = tuple(
                dict.fromkeys(
                    (*config.require("queue.default_queues"), "ai"),
                ),
            )
            worker_task = asyncio.create_task(
                worker.work(
                    queues=queues,
                    concurrency=config.require_int("queue.concurrency"),
                ),
                name="ignite-queue-worker",
            )
        try:
            yield
        finally:
            if worker_task is not None:
                worker_task.cancel()
                await asyncio.gather(worker_task, return_exceptions=True)
            await container.close()
            collect_garbage()
