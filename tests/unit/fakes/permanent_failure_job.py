"""Test double for PermanentFailureJob.

This module implements the PermanentFailureJob test double.
"""

from ignite.app.exceptions import InvalidModelError
from ignite.app.jobs import Job
from tests.unit.fakes.recorder import Recorder


class PermanentFailureJob(Job):
    """A job that fails with an error that retrying cannot fix."""

    tries = 3
    backoff = (0.0,)

    value: str

    async def handle(self, recorder: Recorder) -> None:
        """Raise a permanent error for an unknown model."""
        message = "model is not available"
        raise InvalidModelError(message)
