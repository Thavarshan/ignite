"""Test double for StubMessageModel.

This module implements the StubMessageModel test double.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any


class StubMessageModel:
    """Minimal LangChain stand-in returning a fixed message content."""

    def __init__(self, content: Any) -> None:
        """Store the content to return."""
        self._content = content

    async def ainvoke(self, prompt: str) -> Any:
        """Return a namespace carrying the stubbed content."""
        return SimpleNamespace(content=self._content)
