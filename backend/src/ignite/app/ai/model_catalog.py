"""AI model catalog.

This module implements the AI model catalog.
"""

from collections.abc import Mapping
from typing import Any

from ignite.app.ai.model_definition import ModelDefinition
from ignite.app.support.repository import Config


class ModelCatalog:
    """Read the model catalog from configuration.

    Attributes:
        _config: Application configuration.
    """

    def __init__(self, config: Config) -> None:
        """Store the configuration repository.

        Args:
            config: Application configuration.
        """
        self._config = config

    @property
    def default(self) -> str | None:
        """Return the configured default model identifier.

        Returns:
            The configured default model identifier.
        """
        return self._config.get_str("models.default") or None

    def all(self) -> list[ModelDefinition]:
        """Return every configured model.

        Returns:
            Every configured model.
        """
        entries: list[Mapping[str, Any]] = (
            self._config.get("models.catalog", []) or []
        )
        return [self._build(entry) for entry in entries]

    @staticmethod
    def _build(entry: Mapping[str, Any]) -> ModelDefinition:
        """Build a model definition, filling optional fields."""
        model_id = str(entry["id"])
        return ModelDefinition(
            id=model_id,
            name=str(entry.get("name", model_id)),
            provider=str(entry.get("provider", "unknown")),
        )
