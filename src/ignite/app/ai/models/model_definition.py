"""Model definition record.

This module implements the model definition record.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ignite.app.ai.models.model_capability import ModelCapability
from ignite.app.ai.models.model_parameters import ModelParameters


@dataclass(frozen=True)
class ModelDefinition:
    """A model available to workflows.

    Attributes:
        id: Id.
        name: Name of the record.
        provider: Service provider instance.
        capabilities: Operations supported by this model.
        context_window: Maximum input context length when known.
        parameters: Model-specific request parameters.
    """

    id: str
    name: str
    provider: str
    capabilities: frozenset[ModelCapability] = frozenset(
        {ModelCapability.CHAT},
    )
    context_window: int | None = None
    parameters: ModelParameters = field(default_factory=ModelParameters)
