"""Persistence contract for application knowledge content.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.knowledge_base import KnowledgeBase
    from ignite.app.models.knowledge_document import KnowledgeDocument
    from ignite.app.models.knowledge_source import KnowledgeSource


@runtime_checkable
class KnowledgeRepository(Protocol):
    """Persist the application knowledge base and its source snapshots.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    async def base(self) -> KnowledgeBase | None:
        """Return the singleton application knowledge base.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def save_base(self, base: KnowledgeBase) -> KnowledgeBase:
        """Persist application knowledge-base metadata.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def sources(self) -> Sequence[KnowledgeSource]:
        """Return all registered sources with their documents.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def source(self, source_id: int) -> KnowledgeSource | None:
        """Find a source and load its versioned documents.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def document(
        self,
        source_id: int,
        checksum: str,
    ) -> KnowledgeDocument | None:
        """Find a prior document version by its stable checksum.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def documents(
        self,
        source_id: int,
    ) -> Sequence[KnowledgeDocument]:
        """Return document history without loading it with source metadata.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def save_snapshot(
        self,
        source: KnowledgeSource,
        document: KnowledgeDocument | None,
    ) -> KnowledgeSource:
        """Persist source state and an optional content snapshot atomically.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def delete_source(self, source: KnowledgeSource) -> None:
        """Delete a source and cascade to its derived document snapshots.

        The operation preserves source authorization and provenance rules.
        """
        ...
