"""Knowledge-source registration request.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from urllib.parse import urlparse

from pydantic import Field, model_validator

from ignite.app.enums.knowledge_source_type import KnowledgeSourceType
from ignite.app.http.requests.base import BaseRequest


class StoreKnowledgeSourceRequest(BaseRequest):
    """Register manual text, uploaded text, or an explicitly approved URL.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    name: str = Field(min_length=1, max_length=255)
    source_type: KnowledgeSourceType
    content: str | None = Field(default=None, max_length=1_000_000)
    content_type: str | None = Field(default=None, max_length=160)
    origin_uri: str | None = Field(default=None, max_length=2048)

    @model_validator(mode="after")
    def validate_origin(self) -> "StoreKnowledgeSourceRequest":
        """Require appropriate content/origin for the selected source type.

        The operation preserves source authorization and provenance rules.
        """
        if self.source_type == KnowledgeSourceType.MANUAL:
            _validate_manual(self.content)
        elif self.source_type == KnowledgeSourceType.UPLOAD:
            _validate_upload(self.content, self.content_type)
        else:
            _validate_url(self.origin_uri, self.content)
        return self


def _validate_manual(content: str | None) -> None:
    """Require non-empty content for a manual text source."""
    if not content or not content.strip():
        message = "Manual sources require non-empty text content."
        raise ValueError(message)


def _validate_upload(
    content: str | None,
    content_type: str | None,
) -> None:
    """Require UTF-8 content with a supported plain-text MIME type."""
    if content is None:
        message = "Text uploads require UTF-8 content."
        raise ValueError(message)
    if content_type not in ("text/plain", "text/markdown", "text/x-markdown"):
        message = "Only plain text and Markdown uploads are supported."
        raise ValueError(message)


def _validate_url(origin_uri: str | None, content: str | None) -> None:
    """Require an explicit HTTP(S) URL and no supplied fetched content."""
    parsed = urlparse(origin_uri or "")
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        message = "URL sources require an explicit HTTP(S) URL."
        raise ValueError(message)
    if content is not None:
        message = "URL source content is fetched by ingestion."
        raise ValueError(message)
