"""Set knowledge source availability action.

The action delegates source lifecycle rules to the knowledge manager.
"""

from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.models.knowledge_source import KnowledgeSource


class SetKnowledgeSourceEnabledAction:
    """Enable or disable a source without deleting its history.

    Availability changes remain in the knowledge manager.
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
        enabled: bool,
    ) -> KnowledgeSource:
        """Set availability and return the updated source.

        Args:
            source_id: Identifier of the source to update.
            enabled: Whether the source should be available.

        Returns:
            The updated source.
        """
        return await self.knowledge.set_enabled(
            source_id,
            enabled=enabled,
        )
