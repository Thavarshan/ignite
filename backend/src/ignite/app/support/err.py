"""Failed attempt result.

This module implements the failed attempt result.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Err[E: Exception]:
    """A failed result.

    Attributes:
        error: Error factory or exception instance.
    """

    error: E
