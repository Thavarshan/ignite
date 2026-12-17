"""Route facade.

This module implements the route facade used by the API route definitions.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ignite.routes.route_registration import RouteRegistration

if TYPE_CHECKING:
    from fastapi import APIRouter

    ControllerAction = tuple[type[Any], str]


class Route:
    """Register controller actions on an ``APIRouter``.

    Attributes:
        _router: API router registration.
    """

    def __init__(self, router: APIRouter) -> None:
        """Store the router that routes are registered on.

        Args:
            router: API router registration.
        """
        self._router = router

    def get(
        self,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Register a ``GET`` route for a controller action.

        Args:
            path: Path to resolve.
            action: Action to perform.
            options: Additional options passed through to the framework.

        Returns:
            A ``GET`` route for a controller action.
        """
        return self._add("GET", path, action, **options)

    def post(
        self,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Register a ``POST`` route for a controller action.

        Args:
            path: Path to resolve.
            action: Action to perform.
            options: Additional options passed through to the framework.

        Returns:
            A ``POST`` route for a controller action.
        """
        return self._add("POST", path, action, **options)

    def put(
        self,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Register a ``PUT`` route for a controller action.

        Args:
            path: Path to resolve.
            action: Action to perform.
            options: Additional options passed through to the framework.

        Returns:
            A ``PUT`` route for a controller action.
        """
        return self._add("PUT", path, action, **options)

    def patch(
        self,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Register a ``PATCH`` route for a controller action.

        Args:
            path: Path to resolve.
            action: Action to perform.
            options: Additional options passed through to the framework.

        Returns:
            A ``PATCH`` route for a controller action.
        """
        return self._add("PATCH", path, action, **options)

    def delete(
        self,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Register a ``DELETE`` route for a controller action.

        Args:
            path: Path to resolve.
            action: Action to perform.
            options: Additional options passed through to the framework.

        Returns:
            A ``DELETE`` route for a controller action.
        """
        return self._add("DELETE", path, action, **options)

    def _add(
        self,
        method: str,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Bind ``action`` to ``path`` and register it on the router."""
        controller, action_name = action
        return RouteRegistration(
            self._router,
            path,
            getattr(controller(), action_name),
            method,
            options,
        )
