"""Startup validation of configuration.

This module implements the checks that fail startup on unsupported settings.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.exceptions.invalid_config_error import InvalidConfigError

if TYPE_CHECKING:
    from ignite.app.support.repository import Config


class ConfigValidator:
    """Reject unsupported selectors and missing secrets before serving.

    A typo in a driver name must stop startup, not silently select a default
    transport.
    """

    def validate(self, config: Config) -> None:
        """Check every selector that picks an implementation.

        Args:
            config: Application configuration.

        Raises:
            InvalidConfigError: When a selector names an unsupported choice.
        """
        self._choose(config, "cache.default", ("memory", "redis"))
        self._choose(config, "mail.default", ("log", "resend"))
        self._choose(
            config,
            "auth.default",
            tuple(config.section("auth.guards")),
        )
        setting = config.get_str("auth.registration").lower()
        if setting not in ("", "open", "closed"):
            message = f"{setting!r} is not one of: open, closed."
            raise InvalidConfigError(key="auth.registration", reason=message)
        self._choose(
            config,
            "database.default",
            tuple(config.section("database.connections")),
        )

    def require_app_key(self, config: Config) -> None:
        """Check that the application key is set, as tokens are signed with it.

        Args:
            config: Application configuration.

        Raises:
            InvalidConfigError: When ``app.key`` is empty.
        """
        if not config.get_str("app.key"):
            message = "APP_KEY is empty; run `ignite key:generate` first."
            raise InvalidConfigError(key="app.key", reason=message)

    @staticmethod
    def _choose(config: Config, key: str, choices: tuple[str, ...]) -> None:
        """Require the value at ``key`` to be one of ``choices``."""
        value = config.require_str(key)
        if value.lower() not in choices:
            allowed = ", ".join(choices)
            message = f"{value!r} is not one of: {allowed}."
            raise InvalidConfigError(key=key, reason=message)
