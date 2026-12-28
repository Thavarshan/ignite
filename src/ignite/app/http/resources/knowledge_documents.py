"""Knowledge document history collection resource.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from pydantic import BaseModel

from ignite.app.http.resources.knowledge_document import (
    KnowledgeDocumentResource,
)


class KnowledgeDocumentsResource(BaseModel):
    """Versioned snapshots returned for a registered source.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    data: list[KnowledgeDocumentResource]
