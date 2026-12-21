"""Test double for WorkerContainer.

This module implements the WorkerContainer test double.
"""

from __future__ import annotations

from typing import Any

from ignite.app.events import OutboxRelay
from ignite.app.support.repository import Config
from tests.unit.fakes.fake_request import FakeRequest


class IdleRelay:
    """Outbox relay stand-in that finds nothing to deliver."""

    async def relay(self) -> int:
        """Deliver nothing."""
        return 0


class WorkerContainer:
    """Container that opens fake request scopes."""

    def __init__(self, services: dict[type[Any], Any]) -> None:
        """Store the available services, plus an idle outbox relay."""
        self._services: dict[type[Any], Any] = {
            Config: Config(
                {"events": {"outbox": {"interval_seconds": 0.01}}},
            ),
            OutboxRelay: IdleRelay(),
            **services,
        }

    def __call__(self) -> FakeRequest:
        """Open a new request scope."""
        return FakeRequest(self._services)

    async def get(self, dependency: type[Any]) -> Any:
        """Return the app-scoped service registered for ``dependency``."""
        return self._services[dependency]
