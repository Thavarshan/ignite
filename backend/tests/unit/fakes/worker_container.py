"""Test double for WorkerContainer.

This module implements the WorkerContainer test double.
"""

from __future__ import annotations

from typing import Any

from tests.unit.fakes.fake_request import FakeRequest


class WorkerContainer:
    """Container that opens fake request scopes."""

    def __init__(self, services: dict[type[Any], Any]) -> None:
        """Store the available services."""
        self._services = services

    def __call__(self) -> FakeRequest:
        """Open a new request scope."""
        return FakeRequest(self._services)
