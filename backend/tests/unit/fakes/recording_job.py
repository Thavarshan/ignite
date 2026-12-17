"""Test double for RecordingJob.

This module implements the RecordingJob test double.
"""

from ignite.app.jobs import Job
from tests.unit.fakes.recorder import Recorder


class RecordingJob(Job):
    """A job that records its value."""

    value: str

    async def handle(self, recorder: Recorder) -> None:
        """Record the value."""
        recorder.values.append(self.value)
