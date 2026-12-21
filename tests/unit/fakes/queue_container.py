"""Test double for QueueContainer.

This module implements the QueueContainer test double.
"""

from __future__ import annotations

from typing import Any


class QueueContainer:
    """Resolve dependencies from a fixed mapping."""

    def __init__(self, services: dict[type[Any], Any]) -> None:
        """Store the available services."""
        self._services = services

    async def get(self, dependency: type[Any]) -> Any:
        """Return the service registered for ``dependency``."""
        return self._services[dependency]
