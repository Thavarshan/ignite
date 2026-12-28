"""Single model resource.

This module implements the single model resource.
"""

from pydantic import BaseModel, ConfigDict, Field

from ignite.app.ai.models.model_capability import ModelCapability


class ModelParametersResource(BaseModel):
    """Non-secret request parameters configured for a catalog model.

    These values are safe to return from the model catalog endpoint.
    """

    model_config = ConfigDict(from_attributes=True)

    temperature: float | None = None
    max_output_tokens: int | None = None


class ModelResource(BaseModel):
    """Serialised representation of an available model.

    Attributes:
        id: Id.
        name: Name of the record.
        provider: Service provider instance.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    provider: str
    capabilities: list[ModelCapability] = Field(
        default_factory=lambda: [ModelCapability.CHAT],
    )
    context_window: int | None = None
    parameters: ModelParametersResource = Field(
        default_factory=ModelParametersResource,
    )
