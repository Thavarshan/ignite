"""Test double for FakeConfig.

This module implements the FakeConfig test double.
"""

from __future__ import annotations


class FakeConfig:
    """Minimal Alembic configuration object."""

    def __init__(self, config_file_name: str | None) -> None:
        """Store the optional configuration file name."""
        self.config_file_name = config_file_name
        self.attributes: dict[str, object] = {}
