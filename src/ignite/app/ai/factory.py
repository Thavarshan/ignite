"""Provider-aware LangChain model factories.

The factories use catalog metadata to select registered provider adapters.
"""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING

from ignite.app.ai.cached_chat_model import CachedChatModel
from ignite.app.ai.chat_model import LangChainChatModel
from ignite.app.ai.embedding_model import LangChainEmbeddingModel
from ignite.app.ai.model_capability import ModelCapability
from ignite.app.ai.model_provider import (
    ModelProviderRegistry,
    default_model_provider_registry,
)
from ignite.app.ai.safety import AiSafety
from ignite.app.contracts.chat_model_factory import ChatModelFactory
from ignite.app.contracts.embedding_model_factory import EmbeddingModelFactory

if TYPE_CHECKING:
    from ignite.app.ai.model_catalog import ModelCatalog
    from ignite.app.ai.model_definition import ModelDefinition
    from ignite.app.contracts.cache import Cache
    from ignite.app.contracts.chat_model import ChatModel
    from ignite.app.contracts.embedding_model import EmbeddingModel
    from ignite.app.support.repository import Config


class LangChainChatModelFactory(ChatModelFactory):
    """Create application chat models using catalog-selected adapters.

    The factory also applies owner-scoped completion caching.
    """

    def __init__(
        self,
        config: Config,
        catalog: ModelCatalog,
        cache: Cache | None = None,
        ai_ttl: int = 3600,
        registry: ModelProviderRegistry | None = None,
    ) -> None:
        """Store application configuration and provider registrations.

        Args:
            config: Application configuration.
            catalog: Configured model catalog.
            cache: Optional cache for complete chat responses.
            ai_ttl: Cache lifetime in seconds.
            registry: Registered provider adapters.
        """
        self._config = config
        self._catalog = catalog
        self._cache = cache
        self._ai_ttl = ai_ttl
        self._registry = registry or default_model_provider_registry()

    def create(
        self,
        model: str | None = None,
        *,
        owner: int,
    ) -> ChatModel:
        """Create a chat model for a catalog entry and the given owner.

        Args:
            model: Catalog identifier, or ``None`` for its chat default.
            owner: User identifier used to isolate completion caching.

        Returns:
            The provider-independent chat model adapter.
        """
        definition = self._catalog.resolve_definition(
            model,
            capability=ModelCapability.CHAT,
        )
        adapter = self._registry.validate(
            definition.provider,
            definition.id,
            ModelCapability.CHAT,
        )
        safety = AiSafety(self._config)
        chat_model = LangChainChatModel(
            adapter.create_chat_model(definition, self._config),
            safety=safety,
            model_id=definition.id,
            capabilities=definition.capabilities,
        )
        if self._cache is None:
            return chat_model
        return CachedChatModel(
            chat_model,
            self._cache,
            namespace=self._cache_namespace(owner, definition),
            ttl=self._ai_ttl,
            safety=safety,
        )

    def _cache_namespace(
        self,
        owner: int,
        definition: ModelDefinition,
    ) -> str:
        """Scope completion caching to effective, non-secret model settings."""
        provider = definition.provider
        model_id = definition.id
        parameters = definition.parameters
        config_path = f"ai.{provider.replace('-', '_')}"
        temperature = (
            parameters.temperature
            if parameters.temperature is not None
            else self._config.get_float(f"{config_path}.temperature", 0.0)
        )
        max_output_tokens = (
            parameters.max_output_tokens
            if parameters.max_output_tokens is not None
            else self._config.get_int(f"{config_path}.max_tokens", 2048)
        )
        identity = "|".join(
            (
                provider,
                model_id,
                self._config.get_str(f"{config_path}.base_url"),
                str(temperature),
                str(max_output_tokens),
            ),
        )
        fingerprint = hashlib.sha256(identity.encode()).hexdigest()
        return f"{owner}:{fingerprint}"


class LangChainEmbeddingModelFactory(EmbeddingModelFactory):
    """Create embedding models selected from the configured catalog.

    Embedding models are resolved independently from the chat default.
    """

    def __init__(
        self,
        config: Config,
        catalog: ModelCatalog,
        registry: ModelProviderRegistry | None = None,
    ) -> None:
        """Store configuration, catalog, and provider registrations.

        Args:
            config: Application configuration.
            catalog: Configured model catalog.
            registry: Registered provider adapters.
        """
        self._config = config
        self._catalog = catalog
        self._registry = registry or default_model_provider_registry()

    def create(self, model: str) -> EmbeddingModel:
        """Create embeddings from an explicitly selected catalog model.

        Args:
            model: Catalog identifier with embedding capability.

        Returns:
            The provider-independent embedding model adapter.
        """
        definition = self._catalog.resolve_definition(
            model,
            capability=ModelCapability.EMBEDDINGS,
        )
        adapter = self._registry.validate(
            definition.provider,
            definition.id,
            ModelCapability.EMBEDDINGS,
        )
        return LangChainEmbeddingModel(
            adapter.create_embedding_model(definition, self._config),
        )
