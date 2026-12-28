"""Refresh knowledge source action.

The action delegates refresh scheduling to the knowledge manager.
"""

from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.models.knowledge_source import KnowledgeSource


class RefreshKnowledgeSourceAction:
    """Request a source refresh through the knowledge manager.

    Refresh scheduling remains in the knowledge manager.
    """

    def __init__(self, knowledge: KnowledgeManager) -> None:
        """Store the knowledge manager.

        Args:
            knowledge: Manager that owns knowledge-source lifecycle operations.
        """
        self.knowledge = knowledge

    async def execute(self, source_id: int) -> KnowledgeSource:
        """Request refresh and return the source's current state.

        Args:
            source_id: Identifier of the source to refresh.

        Returns:
            The source after refresh was requested.
        """
        return await self.knowledge.refresh(source_id)
