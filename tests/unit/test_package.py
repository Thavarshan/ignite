"""Tests for the ignite package."""

from ignite import __version__


def test_package_version() -> None:
    """Verify that the package exposes its version."""
    assert __version__ == "0.2.0"
