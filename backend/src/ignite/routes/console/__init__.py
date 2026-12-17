"""Console routes.

This module implements the console command routes.
"""

from ignite.routes.console.commands import (
    forget_failed_job,
    queue_work,
    retry_failed_jobs,
)
from ignite.routes.console.routes import COMMANDS

__all__ = [
    "COMMANDS",
    "forget_failed_job",
    "queue_work",
    "retry_failed_jobs",
]
