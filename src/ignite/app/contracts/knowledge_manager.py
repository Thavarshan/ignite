"""Use-case contract for managing approved support knowledge.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.enums.knowledge_source_type import KnowledgeSourceType
    from ignite.app.models.knowledge_base import KnowledgeBase
    from ignite.app.models.knowledge_document import KnowledgeDocument
    from ignite.app.models.knowledge_source import KnowledgeSource


@runtime_checkable
class KnowledgeManager(Protocol):
    """Expose supported knowledge-base and source lifecycle operations.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    async def base(self) -> KnowledgeBase:
        """Return application knowledge-base metadata.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def update_base(
        self,
        *,
        name: str,
        description: str | None,
    ) -> KnowledgeBase:
        """Update application knowledge-base metadata.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def sources(self) -> Sequence[KnowledgeSource]:
        """List registered knowledge sources.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def get_source(self, source_id: int) -> KnowledgeSource:
        """Return a registered source or raise not found.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def create_source(
        self,
        *,
        name: str,
        source_type: KnowledgeSourceType,
        content: str | None,
        content_type: str | None,
        origin_uri: str | None,
    ) -> KnowledgeSource:
        """Register a source and persist its initial content snapshot.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def update_source(
        self,
        source_id: int,
        *,
        name: str | None,
        content: str | None,
        content_type: str | None,
        origin_uri: str | None,
    ) -> KnowledgeSource:
        """Update source metadata and retain changed content as a version.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def set_enabled(
        self,
        source_id: int,
        *,
        enabled: bool,
    ) -> KnowledgeSource:
        """Enable or disable a source without deleting its provenance.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def refresh(self, source_id: int) -> KnowledgeSource:
        """Mark a source for re-ingestion or remote synchronization.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def delete_source(self, source_id: int) -> None:
        """Delete a source and its versioned content snapshots.

        The operation preserves source authorization and provenance rules.
        """
        ...

    async def documents(
        self,
        source_id: int,
    ) -> Sequence[KnowledgeDocument]:
        """List a source's versioned document snapshots.

        The operation preserves source authorization and provenance rules.
        """
        ...
