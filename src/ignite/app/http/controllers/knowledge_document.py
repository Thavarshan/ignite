"""Knowledge document version API controller.

This module exposes retained document snapshots for a source.
"""

from dishka import FromDishka

from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.resources.knowledge_document import (
    KnowledgeDocumentResource,
)
from ignite.app.http.resources.knowledge_documents import (
    KnowledgeDocumentsResource,
)
from ignite.app.models.user import User
from ignite.app.policies.knowledge_source import KnowledgeSourcePolicy


class KnowledgeDocumentController(Controller):
    """Expose document versions nested under their source.

    Source policy authorization prevents access to unapproved material.
    """

    async def index(
        self,
        source_id: int,
        current: FromDishka[User],
        knowledge: FromDishka[KnowledgeManager],
        policy: FromDishka[KnowledgeSourcePolicy],
    ) -> KnowledgeDocumentsResource:
        """Return all versions and their provenance for a source.

        Args:
            source_id: Source identifier.
            current: Authenticated user.
            knowledge: Knowledge use-case manager.
            policy: Source authorization policy.

        Returns:
            Versioned source document snapshots.
        """
        record = await knowledge.get_source(source_id)
        self.authorize(policy.view(current, record))
        documents = await knowledge.documents(source_id)
        return KnowledgeDocumentsResource(
            data=[
                KnowledgeDocumentResource.model_validate(item)
                for item in documents
            ],
        )
