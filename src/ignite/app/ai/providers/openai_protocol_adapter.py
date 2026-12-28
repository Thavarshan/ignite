"""Shared implementation for OpenAI-protocol providers.

Both adapters use the OpenAI API protocol but read independent settings.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from pydantic import SecretStr

from ignite.app.ai.models.model_capability import ModelCapability
from ignite.app.ai.providers.provider_settings import provider_settings

if TYPE_CHECKING:
    from langchain_core.embeddings import Embeddings
    from langchain_core.language_models.chat_models import BaseChatModel

    from ignite.app.ai.models.model_definition import ModelDefinition
    from ignite.app.support.repository import Config


class OpenAIProtocolAdapter:
    """Build chat and embedding clients using the OpenAI protocol.

    Concrete adapters provide provider-specific configuration paths.
    """

    provider_id: ClassVar[str]
    config_path: ClassVar[str]
    capabilities: ClassVar[frozenset[ModelCapability]] = frozenset(
        {
            ModelCapability.CHAT,
            ModelCapability.STRUCTURED_OUTPUT,
            ModelCapability.STREAMING,
            ModelCapability.TOOL_CALLING,
            ModelCapability.VISION,
            ModelCapability.EMBEDDINGS,
        },
    )

    def create_chat_model(
        self,
        definition: ModelDefinition,
        config: Config,
    ) -> BaseChatModel:
        """Create a chat client with model and provider settings.

        Args:
            definition: Catalog model and request parameter settings.
            config: Application configuration with credentials and endpoint.

        Returns:
            A configured LangChain chat client.
        """
        settings = provider_settings(config, self.config_path)
        return ChatOpenAI(
            model=definition.id,
            api_key=SecretStr(settings.api_key),
            base_url=settings.base_url,
            temperature=(
                definition.parameters.temperature
                if definition.parameters.temperature is not None
                else config.get_float(f"{self.config_path}.temperature", 0.0)
            ),
            max_completion_tokens=(
                definition.parameters.max_output_tokens
                if definition.parameters.max_output_tokens is not None
                else config.get_int(f"{self.config_path}.max_tokens", 2048)
            ),
            timeout=settings.timeout_seconds,
            max_retries=settings.max_retries,
        )

    def create_embedding_model(
        self,
        definition: ModelDefinition,
        config: Config,
    ) -> Embeddings:
        """Create an embedding client with independent provider settings.

        Args:
            definition: Catalog model selected for embedding.
            config: Application configuration with credentials and endpoint.

        Returns:
            A configured LangChain embedding client.
        """
        settings = provider_settings(config, self.config_path)
        return OpenAIEmbeddings.model_validate(
            {
                "model": definition.id,
                "api_key": SecretStr(settings.api_key),
                "base_url": settings.base_url,
                "timeout": settings.timeout_seconds,
                "max_retries": settings.max_retries,
            },
        )
