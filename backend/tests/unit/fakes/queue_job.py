"""Test double for QueueJob.

This module implements the QueueJob test double.
"""

from __future__ import annotations

from ignite.app.jobs import Job


class QueueJob(Job):
    """A job stored on a named queue."""

    queue = "reports"
    tries = 2
    backoff = (1.0, 5.0)
    timeout = 10.0

    value: str

    async def handle(self) -> None:
        """Do nothing."""
