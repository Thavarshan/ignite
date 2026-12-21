"""Test double for ResolvedJob.

This module implements the ResolvedJob test double.
"""

from ignite.app.contracts.mailer import Mailer
from ignite.app.jobs import Job


class ResolvedJob(Job):
    """A job whose handler declares a service dependency."""

    value: str

    async def handle(self, mailer: Mailer) -> None:
        """Use the injected mailer."""
