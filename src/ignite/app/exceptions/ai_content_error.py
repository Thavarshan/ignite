"""Rejected or unsafe AI content.

The exception message intentionally contains no user or model text.
"""

from ignite.app.exceptions.application_error import ApplicationError


class AIContentError(ApplicationError):
    """Raised when AI content violates configured safety limits.

    This exception is safe to render because it does not echo rejected text.
    """

    status_code = 413
    code = "ai_content_rejected"

    def __init__(self) -> None:
        """Create a content rejection without echoing untrusted text.

        The response message is constant to avoid leaking sensitive values.
        """
        super().__init__("AI content was rejected by safety controls.")
