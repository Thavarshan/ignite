"""Configuration loader.

This module implements loading YAML configuration with environment overrides.
"""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import yaml
from dotenv import load_dotenv

from ignite.app.support.repository import Config

if TYPE_CHECKING:
    from collections.abc import Iterable

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"

PROJECT_ROOT = CONFIG_DIR.parents[2]
ENV_FILE = PROJECT_ROOT / ".env"
ENV_PATTERN = re.compile(
    r"\$\{(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?::-(?P<default>[^}]*))?\}",
)


@lru_cache(maxsize=1)
def load_config() -> Config:
    """Load the environment and every YAML file in the config directory.

    Returns:
        The environment and every YAML file in the config directory.
    """
    load_dotenv(ENV_FILE, override=False)

    values: dict[str, Any] = {}
    for path in sorted(CONFIG_DIR.glob("*.yaml")):
        loaded: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
        data = cast("dict[str, Any]", loaded or {})
        values[path.stem] = resolve_values(data)
    return Config(values)


def config(key: str, default: Any = None) -> Any:
    """Return a configuration value using dot notation.

    Args:
        key: Lookup key.
        default: Value used when no value is supplied.

    Returns:
        A configuration value using dot notation.
    """
    return load_config().get(key, default)


def resolve_values(value: Any) -> Any:
    """Recursively resolve environment placeholders in ``value``.

    Strings are expanded from the environment and scalars are coerced to their
    natural types; mappings and lists are rebuilt with their items resolved.
    """
    if isinstance(value, dict):
        mapping = cast("dict[str, Any]", value)
        return {key: resolve_values(item) for key, item in mapping.items()}
    if isinstance(value, list):
        return [resolve_values(item) for item in cast("Iterable[Any]", value)]
    if not isinstance(value, str) or "${" not in value:
        return value

    match = ENV_PATTERN.fullmatch(value)
    if match is not None:
        raw = os.getenv(match.group("name"), match.group("default") or "")
        return _coerce(raw)

    return ENV_PATTERN.sub(_env_value, value)


def _env_value(match: re.Match[str]) -> str:
    """Return the environment value for a placeholder ``match``."""
    return os.getenv(match.group("name"), match.group("default") or "")


def _coerce(raw: str) -> Any:
    """Convert an environment value to the closest YAML scalar."""
    if raw == "":
        return ""
    lowered = raw.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if lowered in {"null", "none"}:
        return None
    try:
        return int(raw)
    except ValueError:
        pass
    try:
        return float(raw)
    except ValueError:
        return raw
