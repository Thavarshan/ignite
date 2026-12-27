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
        self.messages: Any = None

    async def ainvoke(self, prompt: Any) -> Any:
        """Return a namespace carrying the stubbed content."""
        self.messages = prompt
        return SimpleNamespace(content=self._content)
