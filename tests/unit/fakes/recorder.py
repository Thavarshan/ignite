"""Test double for Recorder.

This module implements the Recorder test double.
"""

from __future__ import annotations


class Recorder:
    """Record the jobs that were handled."""

    def __init__(self) -> None:
        """Start with no recorded values."""
        self.values: list[str] = []
