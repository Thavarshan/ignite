"""Streaming chat model contract.

Consumers receive application-facing text fragments.
"""

from collections.abc import AsyncIterator
from typing import Protocol, runtime_checkable


@runtime_checkable
class StreamingChatModel(Protocol):
    """Stream safe text fragments from a chat completion.

    Implementations may buffer output to complete privacy checks first.
    """

    def stream(self, prompt: str) -> AsyncIterator[str]:
        """Yield response text fragments for ``prompt``.

        Args:
            prompt: Text sent as untrusted user input.

        Returns:
            An asynchronous iterator of response fragments.
        """
        ...
