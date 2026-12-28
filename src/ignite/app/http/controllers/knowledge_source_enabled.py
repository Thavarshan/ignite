"""Knowledge source availability API controller.

This module handles source enablement without removing version history.
"""

from dishka import FromDishka

from ignite.app.actions.set_knowledge_source_enabled import (
    SetKnowledgeSourceEnabledAction,
)
from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.set_knowledge_source_enabled import (
    SetKnowledgeSourceEnabledRequest,
)
from ignite.app.http.resources.knowledge_source import KnowledgeSourceResource
from ignite.app.models.user import User
from ignite.app.policies.knowledge_source import KnowledgeSourcePolicy


class KnowledgeSourceEnabledController(Controller):
    """Change whether a source is available to knowledge consumers.

    Disabling a source preserves its retained document versions.
    """

    async def update(
        self,
        source_id: int,
        request: SetKnowledgeSourceEnabledRequest,
        current: FromDishka[User],
        knowledge: FromDishka[KnowledgeManager],
        action: FromDishka[SetKnowledgeSourceEnabledAction],
        policy: FromDishka[KnowledgeSourcePolicy],
    ) -> KnowledgeSourceResource:
        """Enable or disable a source without deleting retained versions.

        Args:
            source_id: Source identifier.
            request: Desired availability.
            current: Authenticated user.
            knowledge: Knowledge use-case manager.
            action: Knowledge-source availability action.
            policy: Source authorization policy.

        Returns:
            Updated source summary.
        """
        record = await knowledge.get_source(source_id)
        self.authorize(policy.update(current, record))
        updated = await action.execute(
            source_id,
            enabled=request.enabled,
        )
        return KnowledgeSourceResource.model_validate(updated)
