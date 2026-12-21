"""Test double for FailingJob.

This module implements the FailingJob test double.
"""

from ignite.app.jobs import Job
from tests.unit.fakes.recorder import Recorder


class FailingJob(Job):
    """A job that always fails."""

    tries = 2
    backoff = (0.0,)

    value: str

    async def handle(self, recorder: Recorder) -> None:
        """Raise after the attempt is recorded."""
        raise RuntimeError("boom")
