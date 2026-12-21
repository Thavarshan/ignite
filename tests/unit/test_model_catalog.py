"""Tests for the model catalog."""

import pytest

from ignite.app.ai.model_catalog import ModelCatalog
from ignite.app.ai.model_definition import ModelDefinition
from ignite.app.exceptions import InvalidModelError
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


def test_model_catalog_rejects_models_outside_the_catalog() -> None:
    """Raise when the requested model, or the missing default, is unknown."""
    catalog = ModelCatalog(
        Config({"models": {"catalog": [{"id": "gpt-4o"}]}}),
    )

    with pytest.raises(InvalidModelError, match="not available"):
        catalog.resolve("unknown-model")
    with pytest.raises(InvalidModelError, match="not available"):
        catalog.resolve()
