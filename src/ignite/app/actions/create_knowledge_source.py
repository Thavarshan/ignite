"""Create knowledge source action.

The action delegates source validation and persistence to the knowledge manager.
"""

from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.enums.knowledge_source_type import KnowledgeSourceType
from ignite.app.models.knowledge_source import KnowledgeSource


class CreateKnowledgeSourceAction:
    """Register an approved knowledge source.

    Source validation and persistence remain in the knowledge manager.
    """

    def __init__(self, knowledge: KnowledgeManager) -> None:
        """Store the knowledge manager.

        Args:
            knowledge: Manager that owns knowledge-source lifecycle operations.
        """
        self.knowledge = knowledge

    async def execute(
        self,
        *,
        name: str,
        source_type: KnowledgeSourceType,
        content: str | None,
        content_type: str | None,
        origin_uri: str | None,
    ) -> KnowledgeSource:
        """Create and return a registered source.

        Args:
            name: Display name of the source.
            source_type: Source's origin type.
            content: Initial text content, when supplied.
            content_type: MIME type of supplied text.
            origin_uri: Approved source URL, when applicable.

        Returns:
            The newly registered source.
        """
        return await self.knowledge.create_source(
            name=name,
            source_type=source_type,
            content=content,
            content_type=content_type,
            origin_uri=origin_uri,
        )
