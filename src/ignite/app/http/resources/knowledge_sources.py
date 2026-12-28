"""Knowledge-source collection resource.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from pydantic import BaseModel

from ignite.app.http.resources.knowledge_source import KnowledgeSourceResource


class KnowledgeSourcesResource(BaseModel):
    """Registered source summaries.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    data: list[KnowledgeSourceResource]
