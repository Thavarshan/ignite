"""Test double for RecordingJobDispatcher.

This module implements the RecordingJobDispatcher test double.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

from ignite.app.contracts.job_dispatcher import JobDispatcher

if TYPE_CHECKING:
    from uuid import UUID

    from ignite.app.jobs.job import Job


class RecordingJobDispatcher(JobDispatcher):
    """Capture dispatched jobs."""

    def __init__(self) -> None:
        """Start with no recorded jobs."""
        self.jobs: list[tuple[Job, float]] = []

    async def dispatch(self, job: Job, *, delay: float = 0.0) -> UUID:
        """Record ``job`` and return a stable identifier."""
        self.jobs.append((job, delay))
        return uuid4()
