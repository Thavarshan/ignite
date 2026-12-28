"""Factory for catalog-selected LangChain embedding models.

The factory resolves capability metadata before constructing provider clients.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.ai.models.langchain_embedding_model import (
    LangChainEmbeddingModel,
)
from ignite.app.ai.models.model_capability import ModelCapability
from ignite.app.ai.providers.model_provider_registry import (
    ModelProviderRegistry,
    default_model_provider_registry,
)
from ignite.app.contracts.embedding_model_factory import EmbeddingModelFactory

if TYPE_CHECKING:
    from ignite.app.ai.models.model_catalog import ModelCatalog
    from ignite.app.contracts.embedding_model import EmbeddingModel
    from ignite.app.support.repository import Config


class LangChainEmbeddingModelFactory(EmbeddingModelFactory):
    """Create embedding models selected from the configured catalog.

    The provider registry validates capabilities before SDK clients are built.
    """

    def __init__(
        self,
        config: Config,
        catalog: ModelCatalog,
        registry: ModelProviderRegistry | None = None,
    ) -> None:
        """Store configuration, catalog, and optional provider registrations.

        Args:
            config: Application settings used for provider client creation.
            catalog: Catalog that resolves model identifiers and capabilities.
            registry: Optional registry of provider-specific adapters.
        """
        self._config = config
        self._catalog = catalog
        self._registry = registry or default_model_provider_registry()

    def create(self, model: str) -> EmbeddingModel:
        """Create an embedding model for the selected catalog entry.

        Args:
            model: Catalog identifier for the requested embedding model.

        Returns:
            An application embedding contract backed by the selected provider.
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
