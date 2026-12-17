"""Test double for DefaultDependencyJob.

This module implements the DefaultDependencyJob test double.
"""

from ignite.app.contracts.mailer import Mailer
from ignite.app.jobs import Job


class DefaultDependencyJob(Job):
    """A job whose handler has a defaulted service argument."""

    value: str

    async def handle(self, mailer: Mailer | None = None) -> None:
        """Ignore the optional mailer."""
