"""Chat model factory contract.

This module implements the chat model factory contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from ignite.app.contracts.chat_model import ChatModel


@runtime_checkable
class ChatModelFactory(Protocol):
    """Create chat models by identifier.

    Implementations of this protocol provide these operations.
    """

    def create(
        self,
        model: str | None = None,
        *,
        owner: int,
    ) -> ChatModel:
        """Return the chat model for ``model`` or the configured default.

        Completions are cached per owner, so one user's responses are never
        served to another user.

        Args:
            model: Model name.
            owner: Identifier of the user the completions belong to.

        Returns:
            The chat model for ``model`` or the configured default.
        """
        ...
