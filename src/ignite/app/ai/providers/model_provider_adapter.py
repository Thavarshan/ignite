"""Contract for adapters that construct provider-backed AI models.

Provider implementations expose chat and embedding client factories.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Protocol

if TYPE_CHECKING:
    from langchain_core.embeddings import Embeddings
    from langchain_core.language_models.chat_models import BaseChatModel

    from ignite.app.ai.models.model_capability import ModelCapability
    from ignite.app.ai.models.model_definition import ModelDefinition
    from ignite.app.support.repository import Config


class ModelProviderAdapter(Protocol):
    """Construct LangChain models for one configured provider.

    Implementations declare supported capabilities and create SDK clients.
    """

    provider_id: ClassVar[str]
    capabilities: ClassVar[frozenset[ModelCapability]]

    def create_chat_model(
        self,
        definition: ModelDefinition,
        config: Config,
    ) -> BaseChatModel:
        """Build a provider-backed chat model.

        Args:
            definition: Catalog entry and model-specific request parameters.
            config: Application configuration for provider credentials.

        Returns:
            The configured LangChain chat model.
        """
        ...

    def create_embedding_model(
        self,
        definition: ModelDefinition,
        config: Config,
    ) -> Embeddings:
        """Build a provider-backed embedding model.

        Args:
            definition: Catalog entry for the embedding model.
            config: Application configuration for provider credentials.

        Returns:
            The configured LangChain embedding implementation.
        """
        ...
