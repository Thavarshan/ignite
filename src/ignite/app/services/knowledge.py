"""Business rules for the application knowledge base and source lifecycle.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from hashlib import sha256

from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.contracts.knowledge_repository import KnowledgeRepository
from ignite.app.enums.knowledge_source_status import KnowledgeSourceStatus
from ignite.app.enums.knowledge_source_type import KnowledgeSourceType
from ignite.app.exceptions.invalid_knowledge_source_error import (
    InvalidKnowledgeSourceError,
)
from ignite.app.exceptions.knowledge_source_not_found_error import (
    KnowledgeBaseNotFoundError,
    KnowledgeSourceNotFoundError,
)
from ignite.app.models.knowledge_base import KnowledgeBase
from ignite.app.models.knowledge_document import KnowledgeDocument
from ignite.app.models.knowledge_source import KnowledgeSource
from ignite.app.support.lookup import require_found


class KnowledgeService(KnowledgeManager):
    """Enforce source versioning, duplicate detection, and deletion rules.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    def __init__(self, repository: KnowledgeRepository) -> None:
        """Store the persistence boundary.

        Args:
            repository: SQL or test knowledge repository.
        """
        self.repository = repository

    async def base(self) -> KnowledgeBase:
        """Return the application knowledge base.

        Returns:
            The singleton knowledge-base record.
        """
        return require_found(
            await self.repository.base(),
            KnowledgeBaseNotFoundError,
        )

    async def update_base(
        self,
        *,
        name: str,
        description: str | None,
    ) -> KnowledgeBase:
        """Update the singleton knowledge-base metadata.

        Args:
            name: Display name.
            description: Optional purpose and usage guidance.

        Returns:
            Updated base record.
        """
        base = await self.base()
        base.name = name
        base.description = description
        return await self.repository.save_base(base)

    async def sources(self) -> Sequence[KnowledgeSource]:
        """List all source records in the application base.

        Returns:
            Sources ordered by most recently updated.
        """
        return await self.repository.sources()

    async def get_source(self, source_id: int) -> KnowledgeSource:
        """Return a source or raise a safe not-found error.

        Args:
            source_id: Source identifier.

        Returns:
            The source and its loaded document history.
        """
        return require_found(
            await self.repository.source(source_id),
            lambda: KnowledgeSourceNotFoundError(source_id),
        )

    async def create_source(
        self,
        *,
        name: str,
        source_type: KnowledgeSourceType,
        content: str | None,
        content_type: str | None,
        origin_uri: str | None,
    ) -> KnowledgeSource:
        """Register a source and store its initial content snapshot.

        Args:
            name: Human-readable source title.
            source_type: Manual, uploaded text, or URL origin.
            content: Optional UTF-8 text content.
            content_type: MIME type or Markdown content type.
            origin_uri: Explicitly registered remote URL, if any.

        Returns:
            Created source.
        """
        base = await self.base()
        source = KnowledgeSource(
            knowledge_base_id=base.id,
            name=name,
            source_type=source_type.value,
            status=(
                KnowledgeSourceStatus.PENDING.value
                if source_type == KnowledgeSourceType.URL
                else KnowledgeSourceStatus.READY.value
            ),
            content_type=content_type,
            origin_uri=origin_uri,
            version=1,
            enabled=True,
            last_synced_at=(
                None
                if source_type == KnowledgeSourceType.URL
                else datetime.now(UTC)
            ),
        )
        checksum = self._checksum(
            content if content is not None else origin_uri,
        )
        source.checksum = checksum
        document = (
            KnowledgeDocument(
                title=name,
                content=content,
                content_type=content_type,
                origin_uri=origin_uri,
                version=1,
                checksum=checksum,
                metadata_json={"source_type": source_type.value},
                processed_at=(
                    datetime.now(UTC)
                    if source_type != KnowledgeSourceType.URL
                    else None
                ),
            )
            if content is not None
            else None
        )
        return await self.repository.save_snapshot(source, document)

    async def update_source(
        self,
        source_id: int,
        *,
        name: str | None,
        content: str | None,
        content_type: str | None,
        origin_uri: str | None,
    ) -> KnowledgeSource:
        """Update source metadata and retain changed text as a new version.

        Args:
            source_id: Source identifier.
            name: Optional replacement name.
            content: Optional replacement text content.
            content_type: Optional content type.
            origin_uri: Optional replacement origin URI.

        Returns:
            Updated source with its version history.
        """
        source = await self.get_source(source_id)
        refresh_required = (
            content_type is not None and content_type != source.content_type
        ) or (origin_uri is not None and origin_uri != source.origin_uri)
        origin_changed = (
            origin_uri is not None and origin_uri != source.origin_uri
        )
        self._apply_metadata(source, name, content_type, origin_uri)
        self._update_url_source(source, origin_uri, origin_changed)
        document = (
            await self._update_content(source, content)
            if content is not None
            else None
        )
        if content is None and refresh_required:
            source.status = self._pending_status(source)
            source.ingestion_error = None
        return await self.repository.save_snapshot(source, document)

    @staticmethod
    def _apply_metadata(
        source: KnowledgeSource,
        name: str | None,
        content_type: str | None,
        origin_uri: str | None,
    ) -> None:
        """Apply supplied source metadata without changing content versions."""
        if name is not None:
            source.name = name
        if content_type is not None:
            source.content_type = content_type
        if origin_uri is not None:
            source.origin_uri = origin_uri

    def _update_url_source(
        self,
        source: KnowledgeSource,
        origin_uri: str | None,
        origin_changed: bool,
    ) -> None:
        """Bump the URL source version when its registered origin changes."""
        if not origin_changed or source.source_type != KnowledgeSourceType.URL:
            return
        source.version += 1
        source.checksum = self._checksum(origin_uri)
        source.status = self._pending_status(source)

    async def _update_content(
        self,
        source: KnowledgeSource,
        content: str,
    ) -> KnowledgeDocument | None:
        """Create a new snapshot when supplied content has a new checksum."""
        self._validate_content_type(source)
        checksum = self._checksum(content)
        if checksum == source.checksum:
            return None
        source.version += 1
        source.checksum = checksum
        source.status = (
            KnowledgeSourceStatus.READY.value
            if source.enabled
            else KnowledgeSourceStatus.DISABLED.value
        )
        source.ingestion_error = None
        source.last_synced_at = datetime.now(UTC)
        if await self.repository.document(source.id, checksum) is not None:
            return None
        return KnowledgeDocument(
            title=source.name,
            content=content,
            content_type=source.content_type,
            origin_uri=source.origin_uri,
            version=source.version,
            checksum=checksum,
            metadata_json={"source_type": source.source_type},
            processed_at=datetime.now(UTC),
        )

    @staticmethod
    def _pending_status(source: KnowledgeSource) -> str:
        """Return pending status unless the source remains disabled."""
        return (
            KnowledgeSourceStatus.PENDING.value
            if source.enabled
            else KnowledgeSourceStatus.DISABLED.value
        )

    @staticmethod
    def _validate_content_type(source: KnowledgeSource) -> None:
        """Reject content that conflicts with its registered source type."""
        if source.source_type == KnowledgeSourceType.URL.value:
            raise InvalidKnowledgeSourceError.url_content()
        if (
            source.source_type == KnowledgeSourceType.UPLOAD.value
            and source.content_type
            not in ("text/plain", "text/markdown", "text/x-markdown")
        ):
            raise InvalidKnowledgeSourceError.unsupported_upload_content_type()

    async def set_enabled(
        self,
        source_id: int,
        *,
        enabled: bool,
    ) -> KnowledgeSource:
        """Enable or disable a source without removing its history.

        Args:
            source_id: Source identifier.
            enabled: Desired availability state.

        Returns:
            Updated source.
        """
        source = await self.get_source(source_id)
        source.enabled = enabled
        if not enabled:
            source.status = KnowledgeSourceStatus.DISABLED.value
        elif (
            source.checksum is not None
            and source.source_type != KnowledgeSourceType.URL.value
        ):
            source.status = KnowledgeSourceStatus.READY.value
        else:
            source.status = KnowledgeSourceStatus.PENDING.value
        return await self.repository.save_snapshot(source, None)

    async def refresh(self, source_id: int) -> KnowledgeSource:
        """Mark a source for the ingestion worker's next processing pass.

        Args:
            source_id: Source identifier.

        Returns:
            Source with pending status.
        """
        source = await self.get_source(source_id)
        source.enabled = True
        source.status = KnowledgeSourceStatus.PENDING.value
        source.ingestion_error = None
        return await self.repository.save_snapshot(source, None)

    async def delete_source(self, source_id: int) -> None:
        """Delete a source and cascade to all of its content snapshots.

        Args:
            source_id: Source identifier.
        """
        source = await self.get_source(source_id)
        await self.repository.delete_source(source)

    async def documents(
        self,
        source_id: int,
    ) -> Sequence[KnowledgeDocument]:
        """List versioned document snapshots for a source.

        Args:
            source_id: Source identifier.

        Returns:
            Source snapshots ordered newest-first.
        """
        await self.get_source(source_id)
        return await self.repository.documents(source_id)

    @staticmethod
    def _checksum(content: str | None) -> str:
        """Return a stable SHA-256 digest for text or registered URI."""
        return sha256((content or "").encode("utf-8")).hexdigest()
