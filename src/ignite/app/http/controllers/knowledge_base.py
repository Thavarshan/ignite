"""Application knowledge-base metadata API controller.

This module exposes the singleton knowledge base metadata actions.
"""

from dishka import FromDishka

from ignite.app.actions.update_knowledge_base import UpdateKnowledgeBaseAction
from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.update_knowledge_base import (
    UpdateKnowledgeBaseRequest,
)
from ignite.app.http.resources.knowledge_base import KnowledgeBaseResource
from ignite.app.models.user import User
from ignite.app.policies.knowledge_base import KnowledgeBasePolicy


class KnowledgeBaseController(Controller):
    """Handle application-level knowledge-base metadata actions.

    Metadata is application-wide and never scoped to a tenant or workspace.
    """

    async def show(
        self,
        current: FromDishka[User],
        knowledge: FromDishka[KnowledgeManager],
        policy: FromDishka[KnowledgeBasePolicy],
    ) -> KnowledgeBaseResource:
        """Return the application-level knowledge base.

        Args:
            current: Authenticated user.
            knowledge: Knowledge use-case manager.
            policy: Base metadata authorization policy.

        Returns:
            The singleton knowledge-base resource.
        """
        self.authorize(policy.view_any(current))
        return KnowledgeBaseResource.model_validate(await knowledge.base())

    async def update(
        self,
        request: UpdateKnowledgeBaseRequest,
        current: FromDishka[User],
        action: FromDishka[UpdateKnowledgeBaseAction],
        policy: FromDishka[KnowledgeBasePolicy],
    ) -> KnowledgeBaseResource:
        """Update the application knowledge-base metadata.

        Args:
            request: Validated metadata changes.
            current: Authenticated user.
            action: Knowledge-base metadata action.
            policy: Base metadata authorization policy.

        Returns:
            Updated base resource.
        """
        self.authorize(policy.update(current, None))
        base = await action.execute(
            name=request.name,
            description=request.description,
        )
        return KnowledgeBaseResource.model_validate(base)
