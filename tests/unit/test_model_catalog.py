"""Tests for the model catalog."""

import pytest

from ignite.app.ai.models.model_capability import ModelCapability
from ignite.app.ai.models.model_catalog import ModelCatalog
from ignite.app.ai.models.model_definition import ModelDefinition
from ignite.app.ai.models.model_parameters import ModelParameters
from ignite.app.exceptions import (
    InvalidModelError,
    UnsupportedModelCapabilityError,
)
from ignite.app.support.repository import Config


def test_model_catalog_reads_configured_models() -> None:
    """Return the default model and every configured entry."""
    catalog = ModelCatalog(
        Config(
            {
                "models": {
                    "default": "gpt-4o-mini",
                    "catalog": [
                        {
                            "id": "gpt-4o-mini",
                            "name": "GPT-4o mini",
                            "provider": "openai",
                        },
                    ],
                },
            },
        ),
    )

    assert catalog.default == "gpt-4o-mini"
    assert catalog.all() == [
        ModelDefinition(
            id="gpt-4o-mini",
            name="GPT-4o mini",
            provider="openai",
        ),
    ]


def test_model_catalog_fills_optional_fields() -> None:
    """Fall back to the identifier and an unknown provider."""
    catalog = ModelCatalog(
        Config({"models": {"catalog": [{"id": "custom-model"}]}}),
    )

    assert catalog.default is None
    assert catalog.all() == [
        ModelDefinition(
            id="custom-model",
            name="custom-model",
            provider="unknown",
        ),
    ]


def test_model_catalog_handles_missing_configuration() -> None:
    """Return no models when the catalog is not configured."""
    catalog = ModelCatalog(Config({}))

    assert catalog.default is None
    assert catalog.all() == []


def test_model_catalog_resolves_requested_or_default_model() -> None:
    """Return the requested catalog model, or the default when omitted."""
    catalog = ModelCatalog(
        Config(
            {
                "models": {
                    "default": "gpt-4o-mini",
                    "catalog": [{"id": "gpt-4o-mini"}, {"id": "gpt-4o"}],
                },
            },
        ),
    )

    assert catalog.resolve() == "gpt-4o-mini"
    assert catalog.resolve("gpt-4o") == "gpt-4o"


def test_model_catalog_exposes_capabilities_parameters_and_defaults() -> None:
    """Resolve capability-specific models and their public metadata."""
    catalog = ModelCatalog(
        Config(
            {
                "models": {
                    "defaults": {"embeddings": "embed-small"},
                    "catalog": [
                        {
                            "id": "chat-model",
                            "provider": "openai",
                            "capabilities": ["chat", "structured_output"],
                            "context_window": 32000,
                            "parameters": {
                                "temperature": 0.2,
                                "max_output_tokens": 512,
                            },
                        },
                        {
                            "id": "embed-small",
                            "provider": "openai",
                            "capabilities": ["embeddings"],
                        },
                    ],
                },
            },
        ),
    )

    definition = catalog.resolve_definition(
        "chat-model",
        capability=ModelCapability.CHAT,
    )
    assert definition.capabilities == frozenset(
        {ModelCapability.CHAT, ModelCapability.STRUCTURED_OUTPUT},
    )
    assert definition.context_window == 32000
    assert definition.parameters == ModelParameters(
        temperature=0.2,
        max_output_tokens=512,
    )
    assert (
        catalog.resolve_definition(
            capability=ModelCapability.EMBEDDINGS,
        ).id
        == "embed-small"
    )
    with pytest.raises(UnsupportedModelCapabilityError):
        catalog.resolve_definition(
            "chat-model",
            capability=ModelCapability.EMBEDDINGS,
        )


def test_model_catalog_rejects_models_outside_the_catalog() -> None:
    """Raise when the requested model, or the missing default, is unknown."""
    catalog = ModelCatalog(
        Config({"models": {"catalog": [{"id": "gpt-4o"}]}}),
    )

    with pytest.raises(InvalidModelError, match="not available"):
        catalog.resolve("unknown-model")
    with pytest.raises(InvalidModelError, match="not available"):
        catalog.resolve()
