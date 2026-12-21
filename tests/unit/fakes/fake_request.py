"""Test double for FakeRequest.

This module implements the FakeRequest test double.
"""

from __future__ import annotations

from typing import Any


class FakeRequest:
    """Request-scoped container used by the worker."""

    def __init__(self, services: dict[type[Any], Any]) -> None:
        """Store the available services."""
        self._services = services

    async def __aenter__(self) -> FakeRequest:
        """Enter the request scope."""
        return self

    async def __aexit__(
        self,
        _exc_type: object,
        exc: object,
        _traceback: object,
    ) -> None:
        """Leave the request scope."""
        return

    async def get(self, dependency: type[Any]) -> Any:
        """Return the service registered for ``dependency``."""
        return self._services[dependency]
