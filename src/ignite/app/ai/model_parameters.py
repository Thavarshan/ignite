"""Public, non-secret parameters for one catalog model.

This module stores provider request options that belong to a model entry.
"""

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class ModelParameters:
    """Validated model-level sampling and output limits.

    The provider's timeout and retry policy remain provider configuration,
    rather than model-specific values.
    """

    temperature: float | None = None
    max_output_tokens: int | None = None
