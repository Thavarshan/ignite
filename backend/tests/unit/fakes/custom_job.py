"""Test double for CustomJob.

This module implements the CustomJob test double.
"""

from ignite.app.jobs import (
    Job,
)


class CustomJob(Job):
    """A job with non-default queue metadata."""

    queue = "custom"
    tries = 3
    backoff = (1.0, 2.0)
    timeout = 5.0

    async def handle(self) -> None:
        """Do nothing."""
