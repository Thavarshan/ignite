"""Update knowledge source action.

The action delegates source lifecycle rules to the knowledge manager.
"""

from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.models.knowledge_source import KnowledgeSource


class UpdateKnowledgeSourceAction:
    """Update source metadata or add a retained content version.

    Source lifecycle rules remain in the knowledge manager.
    """

    def __init__(self, knowledge: KnowledgeManager) -> None:
        """Store the knowledge manager.

        Args:
            knowledge: Manager that owns knowledge-source lifecycle operations.
        """
        self.knowledge = knowledge

    async def execute(
        self,
        source_id: int,
        *,
        name: str | None,
        content: str | None,
        content_type: str | None,
        origin_uri: str | None,
    ) -> KnowledgeSource:
        """Update and return a source.

        Args:
            source_id: Identifier of the source to update.
            name: Replacement display name, when supplied.
            content: Replacement text, when supplied.
            content_type: MIME type of replacement text.
            origin_uri: Replacement source URL.

        Returns:
            The updated source.
        """
        return await self.knowledge.update_source(
            source_id,
            name=name,
            content=content,
            content_type=content_type,
            origin_uri=origin_uri,
        )
