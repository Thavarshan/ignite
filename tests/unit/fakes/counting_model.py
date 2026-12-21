"""Test double for CountingModel.

This module implements the CountingModel test double.
"""

from __future__ import annotations

from ignite.app.contracts.chat_model import ChatModel


class CountingModel(ChatModel):
    """Chat model double that counts its invocations."""

    def __init__(self) -> None:
        """Start with no recorded completions."""
        self.prompts: list[str] = []

    async def complete(self, prompt: str) -> str:
        """Record ``prompt`` and return a derived response."""
        self.prompts.append(prompt)
        return f"response:{prompt}"
