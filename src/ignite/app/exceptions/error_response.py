"""Normalized error response data.

This module implements the normalized error response data.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence


@dataclass(frozen=True)
class ErrorResponse:
    """Normalized error data used for logging and rendering.

    Attributes:
        status_code: HTTP status code.
        code: Code.
        message: Message text.
        errors: Mapping supplied by the caller.
        headers: HTTP headers mapping.
    """

    status_code: int
    code: str
    message: str
    errors: Mapping[str, Sequence[str]] | None = None
    headers: Mapping[str, str] | None = None

    def payload(self) -> dict[str, Any]:
        """Build the JSON body for this error.

        Returns:
            The JSON body for this error.
        """
        body: dict[str, Any] = {
            "code": self.code,
            "message": self.message,
        }
        if self.errors:
            body["errors"] = {
                field: list(messages) for field, messages in self.errors.items()
            }
        return body
