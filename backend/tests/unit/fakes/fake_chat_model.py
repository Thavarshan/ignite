"""Test double for FakeChatModel.

This module implements the FakeChatModel test double.
"""

from __future__ import annotations

from ignite.app.contracts.chat_model import ChatModel


class FakeChatModel(ChatModel):
    """Chat model stub that echoes the prompt."""

    async def complete(self, prompt: str) -> str:
        """Return the prompt prefixed with ``echo:``."""
        return f"echo:{prompt}"
