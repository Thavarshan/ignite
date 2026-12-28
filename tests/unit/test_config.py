"""Tests for the configuration repository."""

# White-box tests exercise the config resolver internals directly.

import os
import re
from pathlib import Path

import pytest

from ignite.app.exceptions.missing_config_error import MissingConfigError
from ignite.app.foundation.loader import config, load_config, resolve_values
from ignite.app.support.repository import Config


def test_config_get_supports_dot_notation() -> None:
    """Read nested values with dot notation."""
    settings = Config({"app": {"name": "Ignite"}})

    assert settings.get("app.name") == "Ignite"
    assert settings.get("app.missing", "fallback") == "fallback"


def test_config_typed_getters() -> None:
    """Return typed values and defaults from the typed getters."""
    settings = Config(
        {
            "values": {
                "text": "text",
                "count": "42",
                "ratio": "1.5",
                "flag": True,
                "number": 7,
            },
        },
    )

    assert settings.get_str("values.text") == "text"
    assert settings.get_str("values.missing", "fallback") == "fallback"
    assert settings.get_int("values.count") == 42
    assert settings.get_int("values.missing", 3) == 3
    assert settings.get_float("values.ratio") == 1.5
    assert settings.get_float("values.missing", 0.5) == 0.5
    assert settings.get_bool("values.flag") is True
    assert settings.get_bool("values.missing", default=True) is True
    assert settings.get_bool("values.number") is True


def test_config_section_returns_mapping() -> None:
    """Return a whole section as a plain mapping."""
    settings = Config({"database": {"default": "postgres"}})

    assert settings.section("database") == {"default": "postgres"}
    assert settings.section("missing") == {}


def test_load_config_reads_yaml_files() -> None:
    """Load every YAML file into the repository."""
    load_config.cache_clear()

    settings = load_config()

    assert settings.get("app.name") == "Ignite"
    assert settings.get("auth.default") == "api"
    assert config("app.env") == "local"


def test_env_example_documents_every_config_override() -> None:
    """Keep the environment template aligned with YAML placeholders."""
    root = Path(__file__).resolve().parents[2]
    placeholders = {
        name
        for path in (root / "src" / "ignite" / "config").glob("*.yaml")
        for name in re.findall(r"\$\{([A-Z][A-Z0-9_]*)", path.read_text())
    }
    documented = {
        line.split("=", maxsplit=1)[0]
        for line in (root / ".env.example").read_text().splitlines()
        if "=" in line and not line.lstrip().startswith("#")
    }

    assert placeholders <= documented


def test_app_env_defaults_to_production(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Treat the application as production when APP_ENV is not set."""
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.setattr(
        "ignite.app.foundation.loader.ENV_FILE",
        tmp_path / "missing.env",
    )
    load_config.cache_clear()

    try:
        assert config("app.env") == "production"
    finally:
        load_config.cache_clear()


def test_load_config_loads_dotenv_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Load a local ``.env`` file before the YAML configuration."""
    env_file = tmp_path / ".env"
    env_file.write_text("IGNITE_DOTENV_TEST=loaded\n", encoding="utf-8")
    monkeypatch.setattr("ignite.app.foundation.loader.ENV_FILE", env_file)
    monkeypatch.delenv("IGNITE_DOTENV_TEST", raising=False)
    load_config.cache_clear()

    try:
        load_config()
        assert os.getenv("IGNITE_DOTENV_TEST") == "loaded"
    finally:
        load_config.cache_clear()
        os.environ.pop("IGNITE_DOTENV_TEST", None)


def test_load_config_resolves_environment_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Override YAML values and preserve their scalar types."""
    monkeypatch.setenv("APP_NAME", "Env Ignite")
    monkeypatch.setenv("APP_DEBUG", "false")
    monkeypatch.setenv("DB_PORT", "6543")
    monkeypatch.setenv("MAIL_FROM", "Env <env@example.com>")
    load_config.cache_clear()

    try:
        settings = load_config()
        assert settings.get("app.name") == "Env Ignite"
        assert settings.get("app.debug") is False
        assert settings.get("database.connections.postgres.port") == 6543
        assert settings.get("mail.from") == "Env <env@example.com>"
    finally:
        load_config.cache_clear()


def test_resolve_coerces_environment_scalars(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Convert booleans, numbers and null values from the environment."""
    monkeypatch.setenv("IGNITE_TEST_BOOL", "true")
    monkeypatch.setenv("IGNITE_TEST_INT", "42")
    monkeypatch.setenv("IGNITE_TEST_FLOAT", "1.5")
    monkeypatch.setenv("IGNITE_TEST_HOST", "db")
    monkeypatch.delenv("IGNITE_TEST_MISSING", raising=False)

    assert resolve_values("${IGNITE_TEST_BOOL}") is True
    assert resolve_values("${IGNITE_TEST_INT}") == 42
    assert resolve_values("${IGNITE_TEST_FLOAT}") == 1.5
    assert resolve_values("${IGNITE_TEST_NULL:-null}") is None
    assert resolve_values("${IGNITE_TEST_MISSING:-fallback}") == "fallback"
    assert resolve_values("${IGNITE_TEST_HOST}:5432") == "db:5432"
    assert (
        resolve_values(
            "${IGNITE_TEST_MISSING:-x}:${IGNITE_TEST_HOST}",
        )
        == "x:db"
    )


def test_resolve_walks_nested_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve placeholders inside nested mappings and sequences."""
    monkeypatch.setenv("IGNITE_TEST_VALUE", "7")

    assert resolve_values({"values": ["${IGNITE_TEST_VALUE}"]}) == {
        "values": [7],
    }


def test_required_accessors_return_values_and_raise_when_missing() -> None:
    """Return required values with their types and fail loudly when absent."""
    config = Config({"queue": {"retries": 3, "flag": "true", "rate": "0.5"}})

    assert config.require_int("queue.retries") == 3
    assert config.require_bool("queue.flag") is True
    assert config.require_float("queue.rate") == 0.5
    assert config.require_str("queue.retries") == "3"
    with pytest.raises(MissingConfigError, match=r"queue\.missing"):
        config.require("queue.missing")
