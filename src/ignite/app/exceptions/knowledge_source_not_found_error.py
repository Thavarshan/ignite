"""Missing knowledge-source exception.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class KnowledgeBaseNotFoundError(ApplicationError):
    """Raised when the singleton application knowledge base is missing.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "knowledge_base_not_found"

    def __init__(self) -> None:
        """Build a safe missing knowledge-base response.

        The operation preserves source authorization and provenance rules.
        """
        super().__init__("Application knowledge base not found.")


class KnowledgeSourceNotFoundError(ApplicationError):
    """Raised when the requested knowledge source does not exist.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "knowledge_source_not_found"

    def __init__(self, source_id: int) -> None:
        """Build a source not-found response.

        Args:
            source_id: Identifier of the requested source.
        """
        super().__init__(f"Knowledge source {source_id} not found.")
