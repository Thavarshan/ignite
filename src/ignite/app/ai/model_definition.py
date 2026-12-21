"""Model definition record.

This module implements the model definition record.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelDefinition:
    """A model available to workflows.

    Attributes:
        id: Id.
        name: Name of the record.
        provider: Service provider instance.
    """

    id: str
    name: str
    provider: str
