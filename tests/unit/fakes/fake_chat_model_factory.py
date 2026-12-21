"""Test double for FakeChatModelFactory.

This module implements the FakeChatModelFactory test double.
"""

from __future__ import annotations

from ignite.app.contracts.chat_model_factory import ChatModelFactory
from tests.unit.fakes.fake_chat_model import FakeChatModel


class FakeChatModelFactory(ChatModelFactory):
    """Chat model factory stub that records requested models."""

    def __init__(self) -> None:
        """Start with no recorded models."""
        self.models: list[str | None] = []
        self.owners: list[int] = []

    def create(
        self,
        model: str | None = None,
        *,
        owner: int,
    ) -> FakeChatModel:
        """Record ``model`` and ``owner`` and return the fake chat model."""
        self.models.append(model)
        self.owners.append(owner)
        return FakeChatModel()
