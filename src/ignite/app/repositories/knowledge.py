"""SQL persistence for the singleton knowledge base and its sources.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from collections.abc import Sequence

from sqlalchemy import func, select

from ignite.app.contracts.knowledge_repository import KnowledgeRepository
from ignite.app.models.knowledge_base import KnowledgeBase
from ignite.app.models.knowledge_document import KnowledgeDocument
from ignite.app.models.knowledge_source import KnowledgeSource
from ignite.app.repositories.repository import Repository


class SqlKnowledgeRepository(
    Repository[KnowledgeSource],
    KnowledgeRepository,
):
    """Persist knowledge metadata and versioned content in SQL.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    model = KnowledgeSource

    async def base(self) -> KnowledgeBase | None:
        """Return the application singleton knowledge base.

        The operation preserves source authorization and provenance rules.
        """
        return await self.session.get(KnowledgeBase, 1)

    async def save_base(self, base: KnowledgeBase) -> KnowledgeBase:
        """Persist application knowledge-base metadata.

        The operation preserves source authorization and provenance rules.
        """
        async with self.transaction():
            self.session.add(base)
            await self.session.flush()
        await self.session.refresh(base)
        return base

    async def sources(self) -> Sequence[KnowledgeSource]:
        """Return source metadata and document counts.

        The operation preserves source authorization and provenance rules.
        """
        statement = select(KnowledgeSource).order_by(
            KnowledgeSource.updated_at.desc(),
            KnowledgeSource.id,
        )
        sources = list((await self.session.scalars(statement)).all())
        counts: dict[int, int] = {}
        if sources:
            result = await self.session.execute(
                select(
                    KnowledgeDocument.source_id,
                    func.count(KnowledgeDocument.id),
                )
                .where(
                    KnowledgeDocument.source_id.in_(
                        [source.id for source in sources],
                    ),
                )
                .group_by(KnowledgeDocument.source_id),
            )
            counts = {
                source_id: int(count) for source_id, count in result.all()
            }
        for source in sources:
            source.document_count = counts.get(source.id, 0)
        return sources

    async def source(self, source_id: int) -> KnowledgeSource | None:
        """Find a source and compute its version count.

        The operation preserves source authorization and provenance rules.
        """
        source = await self.session.get(KnowledgeSource, source_id)
        if source is not None:
            count = await self.session.scalar(
                select(func.count(KnowledgeDocument.id)).where(
                    KnowledgeDocument.source_id == source_id,
                ),
            )
            source.document_count = int(count or 0)
        return source

    async def document(
        self,
        source_id: int,
        checksum: str,
    ) -> KnowledgeDocument | None:
        """Find a document snapshot by source and content checksum.

        The operation preserves source authorization and provenance rules.
        """
        statement = select(KnowledgeDocument).where(
            KnowledgeDocument.source_id == source_id,
            KnowledgeDocument.checksum == checksum,
        )
        return (await self.session.scalars(statement)).one_or_none()

    async def documents(
        self,
        source_id: int,
    ) -> Sequence[KnowledgeDocument]:
        """Return snapshots in descending source-version order.

        The operation preserves source authorization and provenance rules.
        """
        statement = (
            select(KnowledgeDocument)
            .where(KnowledgeDocument.source_id == source_id)
            .order_by(KnowledgeDocument.version.desc())
        )
        return list((await self.session.scalars(statement)).all())

    async def save_snapshot(
        self,
        source: KnowledgeSource,
        document: KnowledgeDocument | None,
    ) -> KnowledgeSource:
        """Persist source metadata and an optional document atomically.

        The operation preserves source authorization and provenance rules.
        """
        async with self.transaction():
            self.session.add(source)
            await self.session.flush()
            if document is not None:
                document.source_id = source.id
                self.session.add(document)
            await self.session.flush()
        await self.session.refresh(source)
        return await self.source(source.id) or source

    async def delete_source(self, source: KnowledgeSource) -> None:
        """Delete a source and cascade to its document snapshots.

        The operation preserves source authorization and provenance rules.
        """
        await self.delete(source)
