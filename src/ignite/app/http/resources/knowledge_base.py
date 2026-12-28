"""Serialized application knowledge-base metadata.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from pydantic import BaseModel, ConfigDict


class KnowledgeBaseResource(BaseModel):
    """Single-tenant knowledge-base name and usage description.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
