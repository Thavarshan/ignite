"""Registry for configured AI provider adapters.

The registry validates provider availability and capability support.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.ai.providers.openai_compatible_adapter import (
    OpenAICompatibleAdapter,
)
from ignite.app.ai.providers.openai_provider_adapter import (
    OpenAIProviderAdapter,
)
from ignite.app.exceptions.invalid_model_provider_error import (
    InvalidModelProviderError,
)
from ignite.app.exceptions.unsupported_model_capability_error import (
    UnsupportedModelCapabilityError,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ignite.app.ai.models.model_capability import ModelCapability
    from ignite.app.ai.providers.model_provider_adapter import (
        ModelProviderAdapter,
    )


class ModelProviderRegistry:
    """Resolve provider identifiers to registered adapters.

    The registry also checks whether an adapter supports each model capability.
    """

    def __init__(self, adapters: Iterable[ModelProviderAdapter]) -> None:
        """Register each adapter once by its public provider identifier.

        Args:
            adapters: Provider implementations available to the application.
        """
        self._adapters: dict[str, ModelProviderAdapter] = {}
        for adapter in adapters:
            if adapter.provider_id in self._adapters:
                message = (
                    f"Provider [{adapter.provider_id}] is registered twice."
                )
                raise ValueError(message)
            self._adapters[adapter.provider_id] = adapter

    def get(self, provider_id: str, model_id: str) -> ModelProviderAdapter:
        """Return an adapter or raise an actionable domain error.

        Args:
            provider_id: Stable identifier used in model configuration.
            model_id: Model identifier included in any error diagnostic.

        Returns:
            The adapter registered for ``provider_id``.
        """
        adapter = self._adapters.get(provider_id)
        if adapter is None:
            raise InvalidModelProviderError(provider_id, model_id)
        return adapter

    def supports(self, provider_id: str, capability: ModelCapability) -> bool:
        """Return whether a registered adapter implements a capability.

        Args:
            provider_id: Stable identifier used in model configuration.
            capability: Required model capability.

        Returns:
            Whether the provider is registered and supports the capability.
        """
        adapter = self._adapters.get(provider_id)
        return adapter is not None and capability in adapter.capabilities

    def validate(
        self,
        provider_id: str,
        model_id: str,
        capability: ModelCapability,
    ) -> ModelProviderAdapter:
        """Resolve an adapter and require it to implement a capability.

        Args:
            provider_id: Stable identifier used in model configuration.
            model_id: Catalog identifier for actionable diagnostics.
            capability: Capability required by the caller.

        Returns:
            The validated provider adapter.
        """
        adapter = self.get(provider_id, model_id)
        if capability not in adapter.capabilities:
            raise UnsupportedModelCapabilityError(
                model_id,
                capability.value,
                provider_id,
            )
        return adapter

    @property
    def provider_ids(self) -> frozenset[str]:
        """Return registered identifiers for safe diagnostics.

        Returns:
            An immutable set of provider identifiers.
        """
        return frozenset(self._adapters)


def default_model_provider_registry() -> ModelProviderRegistry:
    """Build the registry of built-in OpenAI-protocol adapters.

    Returns:
        A registry containing the hosted and compatible OpenAI adapters.
    """
    return ModelProviderRegistry(
        (OpenAIProviderAdapter(), OpenAICompatibleAdapter()),
    )
