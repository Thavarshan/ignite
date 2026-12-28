"""Update knowledge-base metadata action.

The action delegates metadata persistence to the knowledge manager.
"""

from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.models.knowledge_base import KnowledgeBase


class UpdateKnowledgeBaseAction:
    """Update application-wide knowledge-base metadata.

    The action delegates metadata persistence to the knowledge manager.
    """

    def __init__(self, knowledge: KnowledgeManager) -> None:
        """Store the knowledge manager.

        Args:
            knowledge: Manager that owns knowledge-base lifecycle operations.
        """
        self.knowledge = knowledge

    async def execute(
        self,
        *,
        name: str,
        description: str | None,
    ) -> KnowledgeBase:
        """Update and return the singleton knowledge base.

        Args:
            name: Public name of the knowledge base.
            description: Optional description of its purpose.

        Returns:
            The updated knowledge base.
        """
        return await self.knowledge.update_base(
            name=name,
            description=description,
        )
