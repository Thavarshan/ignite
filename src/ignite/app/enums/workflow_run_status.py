"""Workflow run status enum.

This module implements the lifecycle states of a workflow run.
"""

from enum import StrEnum


class WorkflowRunStatus(StrEnum):
    """A lifecycle state of a workflow run.

    Attributes:
        QUEUED: Accepted and waiting for a worker.
        RUNNING: Being executed by a worker.
        COMPLETED: Finished with a response.
        FAILED: Finished with an error.
        CANCELLED: Cancelled before execution began.
    """

    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
