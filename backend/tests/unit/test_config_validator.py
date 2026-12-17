"""Tests for the startup validation of configuration."""

import pytest

from ignite.app.exceptions import InvalidConfigError
from ignite.app.foundation.config_validator import ConfigValidator
from tests.unit.fakes.builders import build_yaml_config


def test_validate_accepts_the_shipped_configuration() -> None:
    """Accept the YAML defaults, which name supported choices."""
    ConfigValidator().validate(build_yaml_config())


def test_validate_rejects_an_unknown_cache_driver() -> None:
    """Refuse a cache driver typo instead of falling back to Redis."""
    config = build_yaml_config(cache={"default": "memcached", "prefix": "x"})

    with pytest.raises(InvalidConfigError, match=r"cache\.default"):
        ConfigValidator().validate(config)


def test_validate_rejects_an_unknown_mail_transport() -> None:
    """Refuse a mail transport typo instead of sending through Resend."""
    config = build_yaml_config(mail={"default": "smtp"})

    with pytest.raises(InvalidConfigError, match=r"mail\.default"):
        ConfigValidator().validate(config)


def test_validate_rejects_an_undefined_guard() -> None:
    """Refuse a default guard that is not configured."""
    config = build_yaml_config(auth={"default": "session", "guards": {}})

    with pytest.raises(InvalidConfigError, match=r"auth\.default"):
        ConfigValidator().validate(config)


def test_validate_compares_choices_case_insensitively() -> None:
    """Accept upper-case selectors, as the providers do."""
    config = build_yaml_config(mail={"default": "LOG"})

    ConfigValidator().validate(config)


def test_require_app_key_rejects_an_empty_key() -> None:
    """Refuse to serve without the key that signs tokens."""
    config = build_yaml_config(
        app={"name": "Ignite", "env": "production", "key": ""}
    )

    with pytest.raises(InvalidConfigError, match=r"app\.key"):
        ConfigValidator().require_app_key(config)


def test_require_app_key_accepts_a_set_key() -> None:
    """Accept any non-empty application key."""
    config = build_yaml_config(
        app={"name": "Ignite", "env": "production", "key": "base64:x"}
    )

    ConfigValidator().require_app_key(config)
