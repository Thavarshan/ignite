"""Knowledge-base metadata update request.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class UpdateKnowledgeBaseRequest(BaseRequest):
    """Metadata fields editable for the singleton application knowledge base.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=4000)
