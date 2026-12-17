"""Test double for AsgiStub.

This module implements the AsgiStub test double.
"""

from __future__ import annotations

from typing import Any


class AsgiStub:
    """Tiny ASGI callable used by the middleware tests."""

    def __init__(self, callback: Any) -> None:
        """Store the callback."""
        self.callback = callback

    async def __call__(
        self,
        scope: Any,
        receive: Any,
        send: Any,
    ) -> None:
        """Invoke the callback."""
        self.callback(scope, receive, send)
