"""Unsupported model capability error.

This module represents unavailable capabilities for catalog models.
"""

from typing import ClassVar

from ignite.app.exceptions.application_error import ApplicationError


class UnsupportedModelCapabilityError(ApplicationError):
    """Raised when a catalog model or adapter lacks a requested capability.

    The failure is reported before work is queued for provider execution.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "unsupported_model_capability"

    def __init__(
        self,
        model: str,
        capability: str,
        provider: str | None = None,
    ) -> None:
        """Build a safe model-capability error.

        Args:
            model: Catalog model identifier.
            capability: Required model operation.
            provider: Optional provider adapter identifier.
        """
        subject = (
            f"Provider [{provider}] model [{model}]"
            if provider
            else f"Model [{model}]"
        )
        message = f"{subject} does not support [{capability}]."
        super().__init__(message)
        self.errors = {
            "model": [message],
            "capability": [message],
        }
