"""Knowledge-source metadata and content update request.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from urllib.parse import urlparse

from pydantic import Field, model_validator

from ignite.app.http.requests.base import BaseRequest


class UpdateKnowledgeSourceRequest(BaseRequest):
    """Update a source title, content snapshot, content type, or origin.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    name: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = Field(default=None, max_length=1_000_000)
    content_type: str | None = Field(default=None, max_length=160)
    origin_uri: str | None = Field(default=None, max_length=2048)

    @model_validator(mode="after")
    def validate_changes(self) -> "UpdateKnowledgeSourceRequest":
        """Reject empty edits and validate explicitly changed URLs.

        The operation preserves source authorization and provenance rules.
        """
        if not self.model_fields_set:
            message = "At least one source field must be supplied."
            raise ValueError(message)
        if self.origin_uri is not None:
            parsed = urlparse(self.origin_uri)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                message = "URL sources require an HTTP(S) origin."
                raise ValueError(message)
        return self
