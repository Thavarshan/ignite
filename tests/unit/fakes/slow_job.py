"""Test double for SlowJob.

This module implements the SlowJob test double.
"""

import asyncio

from ignite.app.jobs import Job
from tests.unit.fakes.recorder import Recorder


class SlowJob(Job):
    """A job that exceeds its timeout."""

    timeout = 0.01

    value: str

    async def handle(self, recorder: Recorder) -> None:
        """Sleep for longer than the timeout."""
        await asyncio.sleep(1)
