"""AI model catalog.

This module implements the AI model catalog.
"""

from collections.abc import Mapping
from typing import Any

from ignite.app.ai.model_definition import ModelDefinition
from ignite.app.exceptions.invalid_model_error import InvalidModelError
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

    def resolve(self, model: str | None = None) -> str:
        """Return the catalog model ``model``, or the default when omitted.

        Args:
            model: Requested model name, or ``None`` for the default.

        Returns:
            The catalog model that will run the request.

        Raises:
            InvalidModelError: When the model is missing from the catalog.
        """
        requested = model if model is not None else self.default
        available = {entry.id for entry in self.all()}
        if requested is None or requested not in available:
            raise InvalidModelError(requested or "")
        return requested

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
