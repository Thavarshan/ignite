"""Delete knowledge source action.

The action delegates source deletion to the knowledge manager.
"""

from ignite.app.contracts.knowledge_manager import KnowledgeManager


class DeleteKnowledgeSourceAction:
    """Delete a source and its retained content versions.

    Source deletion remains in the knowledge manager.
    """

    def __init__(self, knowledge: KnowledgeManager) -> None:
        """Store the knowledge manager.

        Args:
            knowledge: Manager that owns knowledge-source lifecycle operations.
        """
        self.knowledge = knowledge

    async def execute(self, source_id: int) -> None:
        """Delete the source identified by ``source_id``.

        Args:
            source_id: Identifier of the source to delete.
        """
        await self.knowledge.delete_source(source_id)
