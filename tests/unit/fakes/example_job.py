"""Test double for ExampleJob.

This module implements the ExampleJob test double.
"""

from ignite.app.jobs import (
    Job,
)


class ExampleJob(Job):
    """A minimal job used by the queue tests."""

    value: str

    async def handle(self) -> None:
        """Do nothing."""
