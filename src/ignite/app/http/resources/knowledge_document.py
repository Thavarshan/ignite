"""Serialized versioned document provenance.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class KnowledgeDocumentResource(BaseModel):
    """Versioned document content and its stable provenance fields.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    title: str
    content: str | None
    content_type: str | None
    origin_uri: str | None
    version: int
    checksum: str
    metadata: dict[str, str | int | float | bool | None] = Field(
        validation_alias=AliasChoices("metadata_json", "metadata"),
    )
    processed_at: datetime | None
    created_at: datetime
    updated_at: datetime
