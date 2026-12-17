"""Chat model contracts.

This module implements the chat model contracts.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ChatModel(Protocol):
    """Complete a prompt with a chat model.

    Implementations of this protocol provide these operations.
    """

    async def complete(self, prompt: str) -> str:
        """Return the model's response to ``prompt``.

        Args:
            prompt: Prompt text sent to the model.

        Returns:
            The model's response to ``prompt``.
        """
        ...
