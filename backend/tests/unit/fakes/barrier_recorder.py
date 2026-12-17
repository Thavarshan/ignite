"""Test double for BarrierRecorder.

This module implements the BarrierRecorder test double.
"""

from __future__ import annotations

import asyncio


class BarrierRecorder:
    """Coordinate two jobs so they must run at the same time."""

    def __init__(self) -> None:
        """Create a barrier for two workers."""
        self.barrier = asyncio.Barrier(2)
        self.values: list[str] = []
