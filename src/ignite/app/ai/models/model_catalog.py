"""AI model catalog.

This module implements the AI model catalog.
"""

from collections.abc import Mapping
from typing import Any, cast

from ignite.app.ai.models.model_capability import ModelCapability
from ignite.app.ai.models.model_definition import ModelDefinition
from ignite.app.ai.models.model_parameters import ModelParameters
from ignite.app.exceptions.invalid_model_error import InvalidModelError
from ignite.app.exceptions.unsupported_model_capability_error import (
    UnsupportedModelCapabilityError,
)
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

    def default_for(self, capability: ModelCapability) -> str | None:
        """Return a configured model default for the requested capability.

        Args:
            capability: Capability whose default model is requested.

        Returns:
            The configured model identifier, if one is set.
        """
        configured = self._config.get_str(
            f"models.defaults.{capability.value}",
        )
        if configured:
            return configured
        if capability is ModelCapability.CHAT:
            return self.default
        return None

    def resolve(self, model: str | None = None) -> str:
        """Return the catalog model ``model``, or the default when omitted.

        Args:
            model: Requested model name, or ``None`` for the default.

        Returns:
            The catalog model that will run the request.

        Raises:
            InvalidModelError: When the model is missing from the catalog.
        """
        return self.resolve_definition(model).id

    def resolve_definition(
        self,
        model: str | None = None,
        *,
        capability: ModelCapability = ModelCapability.CHAT,
    ) -> ModelDefinition:
        """Resolve an available definition and verify its capability.

        Args:
            model: Requested model identifier or ``None`` for the default.
            capability: Required model capability.

        Returns:
            The matching catalog entry.

        Raises:
            InvalidModelError: When no entry has the requested capability.
        """
        requested = model if model is not None else self.default_for(capability)
        definition = next(
            (entry for entry in self.all() if entry.id == requested),
            None,
        )
        if definition is None:
            raise InvalidModelError(requested or "")
        if capability not in definition.capabilities:
            raise UnsupportedModelCapabilityError(
                definition.id,
                capability.value,
                definition.provider,
            )
        return definition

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
        raw_capabilities = entry.get("capabilities", ["chat"])
        capabilities = frozenset(
            ModelCapability(str(capability)) for capability in raw_capabilities
        )
        raw_parameters = entry.get("parameters", {})
        parameters: dict[str, Any] = (
            cast("dict[str, Any]", raw_parameters)
            if isinstance(raw_parameters, dict)
            else {}
        )
        context_window = entry.get("context_window")
        return ModelDefinition(
            id=model_id,
            name=str(entry.get("name", model_id)),
            provider=str(entry.get("provider", "unknown")),
            capabilities=capabilities,
            context_window=(
                int(context_window) if context_window is not None else None
            ),
            parameters=ModelParameters(
                temperature=(
                    float(parameters["temperature"])
                    if parameters.get("temperature") is not None
                    else None
                ),
                max_output_tokens=(
                    int(parameters["max_output_tokens"])
                    if parameters.get("max_output_tokens") is not None
                    else None
                ),
            ),
        )
