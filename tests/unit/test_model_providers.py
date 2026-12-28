"""Tests for provider registration and model construction."""

from typing import ClassVar, cast

import pytest
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI

from ignite.app.ai.factories.langchain_chat_model_factory import (
    LangChainChatModelFactory,
)
from ignite.app.ai.factories.langchain_embedding_model_factory import (
    LangChainEmbeddingModelFactory,
)
from ignite.app.ai.models.model_capability import ModelCapability
from ignite.app.ai.models.model_catalog import ModelCatalog
from ignite.app.ai.models.model_definition import ModelDefinition
from ignite.app.ai.providers.model_provider_registry import (
    ModelProviderRegistry,
)
from ignite.app.ai.providers.openai_compatible_adapter import (
    OpenAICompatibleAdapter,
)
from ignite.app.exceptions import (
    InvalidConfigError,
    UnsupportedModelCapabilityError,
)
from ignite.app.support.repository import Config


class RecordingProvider:
    """Record the provider adapter selected by the factory."""

    provider_id: ClassVar[str] = "recording"
    capabilities: ClassVar[frozenset[ModelCapability]] = frozenset(
        {ModelCapability.CHAT},
    )

    def __init__(self) -> None:
        """Initialize the model identifiers captured by the adapter."""
        self.created: list[str] = []

    def create_chat_model(
        self,
        definition: ModelDefinition,
        config: Config,
    ) -> BaseChatModel:
        """Record the catalog model selected by the adapter."""
        del config
        self.created.append(definition.id)
        return cast("BaseChatModel", object())

    def create_embedding_model(
        self,
        definition: ModelDefinition,
        config: Config,
    ) -> Embeddings:
        """Provide the adapter protocol's embedding construction method."""
        del definition, config
        return cast("Embeddings", object())


def test_factory_selects_the_catalog_provider_adapter() -> None:
    """Use provider metadata to choose the registered model constructor."""
    provider = RecordingProvider()
    config = Config(
        {
            "models": {
                "default": "recording-model",
                "catalog": [
                    {
                        "id": "recording-model",
                        "provider": "recording",
                        "capabilities": ["chat"],
                    },
                ],
            },
        },
    )
    factory = LangChainChatModelFactory(
        config,
        ModelCatalog(config),
        registry=ModelProviderRegistry([provider]),
    )

    factory.create(owner=42)

    assert provider.created == ["recording-model"]


def test_openai_compatible_adapter_uses_separate_allowlisted_settings() -> None:
    """Construct a compatible client using its configured endpoint."""
    config = Config(
        {
            "ai": {
                "openai_compatible": {
                    "api_key": "compatible-key",
                    "base_url": "https://proxy.example/v1",
                    "allowed_hosts": "proxy.example",
                    "timeout_seconds": 12,
                    "max_retries": 3,
                },
            },
        },
    )
    definition = ModelDefinition(
        id="proxy-model",
        name="Proxy Model",
        provider="openai-compatible",
    )

    model = OpenAICompatibleAdapter().create_chat_model(definition, config)

    assert isinstance(model, ChatOpenAI)
    assert model.model_name == "proxy-model"


def test_openai_compatible_adapter_rejects_unallowlisted_hosts() -> None:
    """Reject untrusted endpoint hosts before constructing a client."""
    config = Config(
        {
            "ai": {
                "openai_compatible": {
                    "api_key": "compatible-key",
                    "base_url": "https://169.254.169.254/latest",
                    "allowed_hosts": "proxy.example",
                },
            },
        },
    )
    definition = ModelDefinition(
        id="proxy-model",
        name="Proxy Model",
        provider="openai-compatible",
    )

    with pytest.raises(InvalidConfigError, match="explicitly allowed host"):
        OpenAICompatibleAdapter().create_chat_model(definition, config)


def test_embedding_factory_rejects_unsupported_provider_capability() -> None:
    """Require both catalog metadata and provider adapter support."""
    provider = RecordingProvider()
    config = Config(
        {
            "models": {
                "defaults": {"embeddings": "chat-only-model"},
                "catalog": [
                    {
                        "id": "chat-only-model",
                        "provider": "recording",
                        "capabilities": ["embeddings"],
                    },
                ],
            },
        },
    )
    factory = LangChainEmbeddingModelFactory(
        config,
        ModelCatalog(config),
        ModelProviderRegistry([provider]),
    )

    with pytest.raises(UnsupportedModelCapabilityError):
        factory.create("chat-only-model")
