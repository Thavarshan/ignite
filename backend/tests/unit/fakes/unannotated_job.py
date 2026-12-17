"""Test double for UnannotatedJob.

This module implements the UnannotatedJob test double.
"""

from ignite.app.contracts.mailer import Mailer
from ignite.app.jobs import Job


class UnannotatedJob(Job):
    """A job whose handler argument has its annotation removed in tests."""

    value: str

    async def handle(
        self,
        mailer: Mailer,
    ) -> None:
        """Ignore the argument."""
