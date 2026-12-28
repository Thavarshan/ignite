"""Invalid knowledge-source configuration exception.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class InvalidKnowledgeSourceError(ApplicationError):
    """Raised when source data is inconsistent with its registered type.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_knowledge_source"

    @classmethod
    def url_content(cls) -> "InvalidKnowledgeSourceError":
        """Build the error for attempts to edit fetched URL content.

        The operation preserves source authorization and provenance rules.
        """
        return cls("url_content")

    @classmethod
    def unsupported_upload_content_type(cls) -> "InvalidKnowledgeSourceError":
        """Build the error for unsupported uploaded text content.

        The operation preserves source authorization and provenance rules.
        """
        return cls("unsupported_upload_content_type")

    def __init__(self, reason: str) -> None:
        """Build a safe validation error for the supplied source reason.

        Args:
            reason: Short validation explanation.
        """
        messages = {
            "url_content": "URL source content is fetched by ingestion",
            "unsupported_upload_content_type": (
                "uploaded content must be plain text or Markdown"
            ),
        }
        detail = messages.get(reason, "source fields are inconsistent")
        message = f"Invalid knowledge source: {detail}."
        super().__init__(message)
        self.errors = {"source": [message]}
