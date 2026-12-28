"""Knowledge source resource API controller.

This module handles source registration, metadata, and deletion.
"""

from dishka import FromDishka
from fastapi import Response

from ignite.app.actions.create_knowledge_source import (
    CreateKnowledgeSourceAction,
)
from ignite.app.actions.delete_knowledge_source import (
    DeleteKnowledgeSourceAction,
)
from ignite.app.actions.update_knowledge_source import (
    UpdateKnowledgeSourceAction,
)
from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.store_knowledge_source import (
    StoreKnowledgeSourceRequest,
)
from ignite.app.http.requests.update_knowledge_source import (
    UpdateKnowledgeSourceRequest,
)
from ignite.app.http.resources.knowledge_source import KnowledgeSourceResource
from ignite.app.http.resources.knowledge_sources import (
    KnowledgeSourcesResource,
)
from ignite.app.models.user import User
from ignite.app.policies.knowledge_source import KnowledgeSourcePolicy


class KnowledgeSourceController(Controller):
    """Handle the standard knowledge source resource actions.

    Source document versions remain attached to their source lifecycle.
    """

    async def index(
        self,
        current: FromDishka[User],
        knowledge: FromDishka[KnowledgeManager],
        policy: FromDishka[KnowledgeSourcePolicy],
    ) -> KnowledgeSourcesResource:
        """List source metadata and processing state.

        Args:
            current: Authenticated user.
            knowledge: Knowledge use-case manager.
            policy: Source authorization policy.

        Returns:
            Source summaries.
        """
        self.authorize(policy.view_any(current))
        records = await knowledge.sources()
        return KnowledgeSourcesResource(
            data=[
                KnowledgeSourceResource.model_validate(item) for item in records
            ],
        )

    async def store(
        self,
        request: StoreKnowledgeSourceRequest,
        current: FromDishka[User],
        action: FromDishka[CreateKnowledgeSourceAction],
        policy: FromDishka[KnowledgeSourcePolicy],
    ) -> KnowledgeSourceResource:
        """Register manual text, textual upload, or explicit URL source.

        Args:
            request: Validated source registration data.
            current: Authenticated user.
            action: Knowledge-source creation action.
            policy: Source authorization policy.

        Returns:
            Created source summary.
        """
        self.authorize(policy.create(current))
        record = await action.execute(
            name=request.name,
            source_type=request.source_type,
            content=request.content,
            content_type=request.content_type,
            origin_uri=request.origin_uri,
        )
        return KnowledgeSourceResource.model_validate(record)

    async def show(
        self,
        source_id: int,
        current: FromDishka[User],
        knowledge: FromDishka[KnowledgeManager],
        policy: FromDishka[KnowledgeSourcePolicy],
    ) -> KnowledgeSourceResource:
        """Return one registered source.

        Args:
            source_id: Source identifier.
            current: Authenticated user.
            knowledge: Knowledge use-case manager.
            policy: Source authorization policy.

        Returns:
            The source summary.
        """
        self.authorize(policy.view_any(current))
        return KnowledgeSourceResource.model_validate(
            await knowledge.get_source(source_id),
        )

    async def update(
        self,
        source_id: int,
        request: UpdateKnowledgeSourceRequest,
        current: FromDishka[User],
        knowledge: FromDishka[KnowledgeManager],
        action: FromDishka[UpdateKnowledgeSourceAction],
        policy: FromDishka[KnowledgeSourcePolicy],
    ) -> KnowledgeSourceResource:
        """Update source metadata or append a changed text version.

        Args:
            source_id: Source identifier.
            request: Validated optional changes.
            current: Authenticated user.
            knowledge: Knowledge use-case manager.
            action: Knowledge-source update action.
            policy: Source authorization policy.

        Returns:
            Updated source summary.
        """
        record = await knowledge.get_source(source_id)
        self.authorize(policy.update(current, record))
        updated = await action.execute(
            source_id,
            name=request.name,
            content=request.content,
            content_type=request.content_type,
            origin_uri=request.origin_uri,
        )
        return KnowledgeSourceResource.model_validate(updated)

    async def destroy(
        self,
        source_id: int,
        current: FromDishka[User],
        knowledge: FromDishka[KnowledgeManager],
        action: FromDishka[DeleteKnowledgeSourceAction],
        policy: FromDishka[KnowledgeSourcePolicy],
    ) -> Response:
        """Delete a source and its document snapshots.

        Args:
            source_id: Source identifier.
            current: Authenticated user.
            knowledge: Knowledge use-case manager.
            action: Knowledge-source deletion action.
            policy: Source authorization policy.

        Returns:
            Empty 204 response.
        """
        record = await knowledge.get_source(source_id)
        self.authorize(policy.delete(current, record))
        await action.execute(source_id)
        return Response(status_code=204)
