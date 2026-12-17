"""Test double for ConcurrentJob.

This module implements the ConcurrentJob test double.
"""

from ignite.app.jobs import Job
from tests.unit.fakes.barrier_recorder import BarrierRecorder


class ConcurrentJob(Job):
    """A job that waits for another job to start."""

    value: str

    async def handle(self, recorder: BarrierRecorder) -> None:
        """Synchronise with the other worker."""
        recorder.values.append(self.value)
        await recorder.barrier.wait()
