"""Route registration with per-route middleware.

This module implements the route registration with per-route middleware.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from fastapi.params import Depends
from fastapi.routing import APIRoute

if TYPE_CHECKING:
    from collections.abc import Callable

    from fastapi import APIRouter


class RouteRegistration:
    """A registered route that accepts per-route middleware.

    Attributes:
        _router: API router registration.
        _path: Path to resolve.
        _endpoint: Callable supplied by the caller.
        _method: HTTP method.
        _options: Additional options passed through to the framework.
    """

    def __init__(
        self,
        router: APIRouter,
        path: str,
        endpoint: Callable[..., Any],
        method: str,
        options: dict[str, Any],
    ) -> None:
        """Store the route definition and register it on ``router``.

        Args:
            router: API router registration.
            path: Path to resolve.
            endpoint: Callable supplied by the caller.
            method: HTTP method.
            options: Additional options passed through to the framework.
        """
        self._router = router
        self._path = path
        self._endpoint = endpoint
        self._method = method
        self._options = options
        self._dependencies: list[Any] = list(options.pop("dependencies", ()))
        self._route: APIRoute | None = None
        self._register()

    def middleware(self, *middleware: Any) -> RouteRegistration:
        """Attach per-route middleware dependencies to this route.

        Args:
            middleware: Middleware classes to register.

        Returns:
            Per-route middleware dependencies to this route.
        """
        self._dependencies.extend(middleware)
        self._register()
        return self

    def _register(self) -> None:
        """(Re)register the route with the current dependencies."""
        if self._route is not None:
            self._router.routes.remove(self._route)
        self._router.add_api_route(
            self._path,
            self._endpoint,
            methods=[self._method],
            dependencies=[
                dependency
                if isinstance(dependency, Depends)
                else Depends(dependency)
                for dependency in self._dependencies
            ],
            **self._options,
        )
        added = self._router.routes[-1]
        if not isinstance(added, APIRoute):
            message = "The router did not register an API route."
            raise TypeError(message)
        self._route = added
