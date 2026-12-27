"""Invalid model provider error.

This module represents an unregistered model provider.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class InvalidModelProviderError(ApplicationError):
    """Raised when a catalog model names an unavailable provider.

    The exception can be safely surfaced as a domain validation error.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_model_provider"

    def __init__(self, provider: str, model: str) -> None:
        """Build a safe error identifying the provider and model.

        Args:
            provider: Unregistered provider identifier.
            model: Catalog model identifier.
        """
        message = (
            f"The provider [{provider}] for model [{model}] is not available."
        )
        super().__init__(message)
        self.errors = {"provider": [message], "model": [message]}
