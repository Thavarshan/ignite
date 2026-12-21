"""Configuration repository.

This module implements the read-only configuration repository.
"""

from __future__ import annotations

from typing import Any, cast

from dotty_dictionary._dotty_dictionary import Dotty

from ignite.app.exceptions.missing_config_error import MissingConfigError


class Config:
    """Read-only configuration repository with dot-notation access.

    Attributes:
        values: Mapping of configuration values.
    """

    def __init__(self, values: dict[str, Any]) -> None:
        """Wrap ``values`` in a dot-accessible structure.

        Args:
            values: Mapping of configuration values.
        """
        self._values = Dotty(values)

    def get(self, key: str, default: Any = None) -> Any:
        """Return the value at ``key`` (for example ``"app.name"``).

        Args:
            key: Lookup key.
            default: Value used when no value is supplied.

        Returns:
            The value at ``key`` (for example ``"app.name"``).
        """
        return self._values.get(key, default)

    def require(self, key: str) -> Any:
        """Return the value at ``key``, raising when it has no value.

        Args:
            key: Lookup key.

        Returns:
            The value at ``key``.

        Raises:
            MissingConfigError: When the key has no value.
        """
        value = self.get(key)
        if value is None:
            raise MissingConfigError(key)
        return value

    def require_str(self, key: str) -> str:
        """Return the required value at ``key`` as a string.

        Args:
            key: Lookup key.

        Returns:
            The value at ``key`` as a string.
        """
        return str(self.require(key))

    def require_int(self, key: str) -> int:
        """Return the required value at ``key`` as an integer.

        Args:
            key: Lookup key.

        Returns:
            The value at ``key`` as an integer.
        """
        return int(self.require(key))

    def require_float(self, key: str) -> float:
        """Return the required value at ``key`` as a float.

        Args:
            key: Lookup key.

        Returns:
            The value at ``key`` as a float.
        """
        return float(self.require(key))

    def require_bool(self, key: str) -> bool:
        """Return the required value at ``key`` as a boolean.

        Args:
            key: Lookup key.

        Returns:
            The value at ``key`` as a boolean.
        """
        value = self.require(key)
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)

    def get_str(self, key: str, default: str = "") -> str:
        """Return the value at ``key`` as a string.

        Args:
            key: Lookup key.
            default: Value used when no value is supplied.

        Returns:
            The value at ``key`` as a string.
        """
        return str(self.get(key, default))

    def get_int(self, key: str, default: int = 0) -> int:
        """Return the value at ``key`` as an integer.

        Args:
            key: Lookup key.
            default: Value used when no value is supplied.

        Returns:
            The value at ``key`` as an integer.
        """
        return int(self.get(key, default))

    def get_float(self, key: str, default: float = 0.0) -> float:
        """Return the value at ``key`` as a float.

        Args:
            key: Lookup key.
            default: Value used when no value is supplied.

        Returns:
            The value at ``key`` as a float.
        """
        return float(self.get(key, default))

    def get_bool(self, key: str, default: bool = False) -> bool:
        """Return the value at ``key`` as a boolean.

        Args:
            key: Lookup key.
            default: Value used when no value is supplied.

        Returns:
            The value at ``key`` as a boolean.
        """
        value = self.get(key, default)
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)

    def section(self, name: str) -> dict[str, Any]:
        """Return the mapping at ``name`` using dot notation.

        Args:
            name: Name of the record.

        Returns:
            The mapping at ``name`` using dot notation.
        """
        values: Any = self._values.get(name, {})
        return cast("dict[str, Any]", dict(values))
