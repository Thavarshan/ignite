"""Provider adapter registry for chat and embedding models.

Provider SDKs are confined to concrete adapters behind this module.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Protocol

from ignite.app.ai.openai_adapter import (
    OpenAICompatibleAdapter,
    OpenAIProviderAdapter,
)
from ignite.app.exceptions.invalid_model_provider_error import (
    InvalidModelProviderError,
)
from ignite.app.exceptions.unsupported_model_capability_error import (
    UnsupportedModelCapabilityError,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

    from langchain_core.embeddings import Embeddings
    from langchain_core.language_models.chat_models import BaseChatModel

    from ignite.app.ai.model_capability import ModelCapability
    from ignite.app.ai.model_definition import ModelDefinition
    from ignite.app.support.repository import Config


class ModelProviderAdapter(Protocol):
    """Construct LangChain models for one configured provider.

    Implementations isolate provider-specific configuration and SDK details.
    """

    provider_id: ClassVar[str]
    capabilities: ClassVar[frozenset[ModelCapability]]

    def create_chat_model(
        self,
        definition: ModelDefinition,
        config: Config,
    ) -> BaseChatModel:
        """Build a chat client without exposing it to application services.

        Args:
            definition: Catalog entry identifying the provider model.
            config: Application configuration containing provider settings.

        Returns:
            A LangChain chat implementation for adapter use.
        """
        ...

    def create_embedding_model(
        self,
        definition: ModelDefinition,
        config: Config,
    ) -> Embeddings:
        """Build an embedding client for the configured model.

        Args:
            definition: Catalog entry identifying the embedding model.
            config: Application configuration containing provider settings.

        Returns:
            A LangChain embedding implementation for adapter use.
        """
        ...


class ModelProviderRegistry:
    """Resolve provider identifiers to registered adapters.

    Duplicate provider identifiers are rejected during registration.
    """

    def __init__(self, adapters: Iterable[ModelProviderAdapter]) -> None:
        """Register each adapter once by its public provider identifier.

        Args:
            adapters: Provider adapters available to model factories.
        """
        self._adapters: dict[str, ModelProviderAdapter] = {}
        for adapter in adapters:
            if adapter.provider_id in self._adapters:
                message = (
                    f"Provider [{adapter.provider_id}] is registered twice."
                )
                raise ValueError(message)
            self._adapters[adapter.provider_id] = adapter

    def get(self, provider_id: str, model_id: str) -> ModelProviderAdapter:
        """Return an adapter or raise an actionable domain error.

        Args:
            provider_id: Provider identifier from the catalog.
            model_id: Model identifier to include in a safe error.

        Returns:
            The registered provider adapter.
        """
        adapter = self._adapters.get(provider_id)
        if adapter is None:
            raise InvalidModelProviderError(provider_id, model_id)
        return adapter

    def supports(self, provider_id: str, capability: ModelCapability) -> bool:
        """Return whether a registered adapter implements a capability.

        Args:
            provider_id: Provider identifier to check.
            capability: Capability to check for the adapter.

        Returns:
            Whether the provider is registered with that capability.
        """
        adapter = self._adapters.get(provider_id)
        return adapter is not None and capability in adapter.capabilities

    def validate(
        self,
        provider_id: str,
        model_id: str,
        capability: ModelCapability,
    ) -> ModelProviderAdapter:
        """Resolve an adapter and require it to implement a capability.

        Args:
            provider_id: Provider identifier from the catalog.
            model_id: Catalog model identifier.
            capability: Required model operation.

        Returns:
            The compatible provider adapter.

        Raises:
            InvalidModelProviderError: When the provider is not registered.
            UnsupportedModelCapabilityError: When the adapter lacks support.
        """
        adapter = self.get(provider_id, model_id)
        if capability not in adapter.capabilities:
            raise UnsupportedModelCapabilityError(
                model_id,
                capability.value,
                provider_id,
            )
        return adapter

    @property
    def provider_ids(self) -> frozenset[str]:
        """Return the registered identifiers for safe diagnostics.

        Returns:
            An immutable set of provider identifiers.
        """
        return frozenset(self._adapters)


def default_model_provider_registry() -> ModelProviderRegistry:
    """Build the built-in OpenAI and OpenAI-compatible adapter registry.

    Returns:
        A registry containing the supported built-in adapters.
    """
    return ModelProviderRegistry(
        (OpenAIProviderAdapter(), OpenAICompatibleAdapter()),
    )
