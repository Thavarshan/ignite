"""Knowledge source refresh API controller.

This module marks sources for the ingestion worker.
"""

from dishka import FromDishka

from ignite.app.actions.refresh_knowledge_source import (
    RefreshKnowledgeSourceAction,
)
from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.resources.knowledge_source import KnowledgeSourceResource
from ignite.app.models.user import User
from ignite.app.policies.knowledge_source import KnowledgeSourcePolicy


class KnowledgeSourceRefreshController(Controller):
    """Request synchronization of a registered source.

    Fetching and durable ingestion are handled by the later ingestion feature.
    """

    async def refresh(
        self,
        source_id: int,
        current: FromDishka[User],
        knowledge: FromDishka[KnowledgeManager],
        action: FromDishka[RefreshKnowledgeSourceAction],
        policy: FromDishka[KnowledgeSourcePolicy],
    ) -> KnowledgeSourceResource:
        """Mark a source for the ingestion/synchronization worker.

        Args:
            source_id: Source identifier.
            current: Authenticated user.
            knowledge: Knowledge use-case manager.
            action: Knowledge-source refresh action.
            policy: Source authorization policy.

        Returns:
            Source with pending processing status.
        """
        record = await knowledge.get_source(source_id)
        self.authorize(policy.update(current, record))
        refreshed = await action.execute(source_id)
        return KnowledgeSourceResource.model_validate(refreshed)
