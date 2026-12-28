"""Input and output controls for AI workflows.

Prompt injection cannot be reliably detected or removed, so the application
uses explicit message roles, least privilege and validation instead of relying
on a classifier to make untrusted content safe.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, cast

from ignite.app.exceptions.ai_content_error import AIContentError
from ignite.app.exceptions.invalid_config_error import InvalidConfigError

if TYPE_CHECKING:
    from ignite.app.support.repository import Config


_EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
_PHONE = re.compile(r"(?<!\w)\+?\d[\d ().-]{7,}\d(?!\w)")
_SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_CARD = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token)"
    r"(\s*[:=]\s*)([^\s,;]+)",
)
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_TOKEN = re.compile(
    r"\b(?:"
    r"sk-[A-Za-z0-9_-]{16,}|"
    r"gh[pousr]_[A-Za-z0-9_]{20,}|"
    r"github_pat_[A-Za-z0-9_]{20,}|"
    r"AKIA[0-9A-Z]{16}|"
    r"xox[baprs]-[A-Za-z0-9-]{10,}"
    r")\b",
)


class AiSafety:
    """Apply configured limits, redaction and retention to AI data.

    Attributes:
        max_input_chars: Maximum text accepted as model input.
        max_output_chars: Maximum text accepted from a model.
        retention_days: Age after which workflow records are deleted.
    """

    def __init__(self, config: Config | None = None) -> None:
        """Build controls from configuration or conservative defaults.

        Missing settings use secure, bounded defaults.
        """
        self.max_input_chars = _config_int(
            config,
            "ai.safety.max_input_chars",
            4000,
        )
        self.max_output_chars = _config_int(
            config,
            "ai.safety.max_output_chars",
            16000,
        )
        self.retention_days = _config_int(
            config,
            "ai.safety.retention_days",
            30,
        )
        self.redact_pii = _config_bool(
            config,
            "ai.safety.redact_pii",
        )
        self.redact_secrets = _config_bool(
            config,
            "ai.safety.redact_secrets",
        )
        _require_positive("ai.safety.max_input_chars", self.max_input_chars)
        _require_positive("ai.safety.max_output_chars", self.max_output_chars)
        _require_positive("ai.safety.retention_days", self.retention_days)
        if config is not None:
            _require_retention_window(
                self.retention_days,
                config.get_float("ai.quota.window_seconds", 86400.0),
            )

    def prepare_input(self, text: object) -> str:
        """Validate and redact text before storage or provider calls.

        Raises:
            AIContentError: When input is empty or exceeds the configured size.
        """
        if not isinstance(text, str) or not text.strip():
            raise AIContentError
        if len(text) > self.max_input_chars:
            raise AIContentError
        return self.redact(text)

    def prepare_output(self, text: object) -> str:
        """Validate and redact output before use or persistence.

        Raises:
            AIContentError: When output is not text or exceeds its size limit.
        """
        if not isinstance(text, str):
            raise AIContentError
        if len(text) > self.max_output_chars:
            raise AIContentError
        return self.redact(text)

    def redact(self, text: str) -> str:
        """Redact enabled PII and secret patterns from ``text``.

        Returns:
            Text with detected sensitive values replaced by markers.
        """
        if self.redact_secrets:
            text = _SECRET_ASSIGNMENT.sub(r"\1\2[REDACTED]", text)
            text = _BEARER.sub("Bearer [REDACTED]", text)
            text = _TOKEN.sub("[REDACTED]", text)
        if self.redact_pii:
            text = _EMAIL.sub("[REDACTED_EMAIL]", text)
            text = _SSN.sub("[REDACTED_PII]", text)
            text = _PHONE.sub(_redact_phone, text)
            text = _CARD.sub(_redact_card, text)
        return text

    def redact_data(self, value: object) -> object:
        """Redact sensitive text recursively from JSON-compatible data.

        Returns:
            The redacted JSON-compatible value.
        """
        if isinstance(value, str):
            return self.redact(value)
        if isinstance(value, list):
            list_values = cast("list[object]", value)
            return [self.redact_data(item) for item in list_values]
        if isinstance(value, dict):
            dict_values = cast("dict[object, object]", value)
            return {
                str(key): (
                    "[REDACTED]"
                    if _sensitive_key(str(key))
                    else self.redact_data(item)
                )
                for key, item in dict_values.items()
            }
        return value


def _redact_phone(match: re.Match[str]) -> str:
    """Redact phone-like values without masking short dates or IDs."""
    value = match.group()
    digits = sum(character.isdigit() for character in value)
    return "[REDACTED_PHONE]" if 9 <= digits <= 15 else value


def _sensitive_key(key: str) -> bool:
    """Return whether a structured field name suggests a secret."""
    normalized = key.casefold().replace("-", "_")
    return any(
        marker in normalized
        for marker in (
            "password",
            "secret",
            "api_key",
            "token",
            "credential",
        )
    )


def _redact_card(match: re.Match[str]) -> str:
    """Redact long digit sequences that could contain payment card data."""
    digits = sum(character.isdigit() for character in match.group())
    return "[REDACTED_CARD]" if 13 <= digits <= 19 else match.group()


def _config_int(config: Config | None, key: str, default: int) -> int:
    """Return an integer setting, falling back when config is absent."""
    return default if config is None else config.get_int(key, default)


def _config_bool(config: Config | None, key: str) -> bool:
    """Return an enabled-by-default boolean setting."""
    return True if config is None else config.get_bool(key, default=True)


def _require_positive(key: str, value: int) -> None:
    """Reject non-positive size or retention settings."""
    if value < 1:
        raise InvalidConfigError(
            key=key,
            reason="must be greater than zero.",
        )


def _require_retention_window(retention_days: int, quota_window: float) -> None:
    """Keep usage records for at least the complete quota window."""
    if retention_days * 86400 < quota_window:
        raise InvalidConfigError(
            key="ai.safety.retention_days",
            reason="must cover the full AI quota window.",
        )
