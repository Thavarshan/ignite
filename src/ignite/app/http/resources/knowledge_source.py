"""Serialized knowledge source and processing status.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class KnowledgeSourceResource(BaseModel):
    """Source registration, provenance, and lifecycle status.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    knowledge_base_id: int
    name: str
    source_type: str
    status: str
    content_type: str | None
    origin_uri: str | None
    version: int
    checksum: str | None
    enabled: bool
    last_synced_at: datetime | None
    ingestion_error: str | None
    document_count: int
    created_at: datetime
    updated_at: datetime
