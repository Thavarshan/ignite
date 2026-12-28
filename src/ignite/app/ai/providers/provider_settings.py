"""Validated connection settings for AI providers.

Endpoint validation restricts outbound requests to explicitly allowed hosts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from ignite.app.exceptions.invalid_config_error import InvalidConfigError

if TYPE_CHECKING:
    from ignite.app.support.repository import Config


@dataclass(frozen=True, kw_only=True)
class _ProviderSettings:
    """Validated connection settings with the API key omitted from reprs.

    The secret remains available to client factories without leaking in logs.
    """

    api_key: str = field(repr=False)
    base_url: str
    timeout_seconds: float
    max_retries: int


def provider_settings(config: Config, path: str) -> _ProviderSettings:
    """Read provider settings and enforce the outbound host allowlist.

    Args:
        config: Application configuration containing endpoint and credentials.
        path: Configuration prefix for the selected AI provider.

    Returns:
        Validated connection settings with the secret excluded from reprs.

    Raises:
        InvalidConfigError: If the endpoint or retry settings are invalid.
    """
    raw_url = config.require_str(f"{path}.base_url")
    parsed = urlsplit(raw_url)
    allowed_hosts = _allowed_hosts(config, path)
    if not _provider_url_is_allowed(parsed, allowed_hosts):
        raise InvalidConfigError(
            key=f"{path}.base_url",
            reason="must use HTTPS and an explicitly allowed host.",
        )
    timeout = config.get_float(f"{path}.timeout_seconds", 30.0)
    retries = config.get_int(f"{path}.max_retries", 1)
    if timeout <= 0:
        raise InvalidConfigError(
            key=f"{path}.timeout_seconds",
            reason="must be greater than zero.",
        )
    if retries < 0:
        raise InvalidConfigError(
            key=f"{path}.max_retries",
            reason="must be zero or greater.",
        )
    return _ProviderSettings(
        api_key=config.get_str(f"{path}.api_key"),
        base_url=raw_url.rstrip("/"),
        timeout_seconds=timeout,
        max_retries=retries,
    )


def _provider_url_is_allowed(parsed: object, allowed_hosts: set[str]) -> bool:
    """Check URL scheme, host, port and user-supplied URL components."""
    hostname = (getattr(parsed, "hostname", None) or "").lower().rstrip(".")
    return all(
        (
            getattr(parsed, "scheme", None) == "https",
            _uses_default_https_port(parsed),
            hostname in allowed_hosts,
            getattr(parsed, "username", None) is None,
            getattr(parsed, "password", None) is None,
            not getattr(parsed, "query", ""),
            not getattr(parsed, "fragment", ""),
        ),
    )


def _uses_default_https_port(parsed: object) -> bool:
    """Allow implicit HTTPS port or explicit port 443 only."""
    try:
        return getattr(parsed, "port", None) in (None, 443)
    except ValueError:
        return False


def _allowed_hosts(config: Config, path: str) -> set[str]:
    """Return normalized exact hosts configured for one provider."""
    fallback = "api.openai.com" if path == "ai.openai" else ""
    raw_hosts = config.get(f"{path}.allowed_hosts", fallback)
    entries = raw_hosts.split(",") if isinstance(raw_hosts, str) else raw_hosts
    return {
        str(host).strip().lower().rstrip(".")
        for host in entries
        if str(host).strip()
    }
