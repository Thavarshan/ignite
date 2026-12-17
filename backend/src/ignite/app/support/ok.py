"""Successful attempt result.

This module implements the successful attempt result.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Ok[T]:
    """A successful result.

    Attributes:
        value: Value to process.
    """

    value: T
