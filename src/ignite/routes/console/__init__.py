"""Console routes.

This module implements the console command routes.
"""

from ignite.routes.console.commands import (
    ai_prune,
    forget_failed_job,
    queue_work,
    retry_failed_jobs,
    seed_load,
)
from ignite.routes.console.routes import COMMANDS

__all__ = [
    "COMMANDS",
    "ai_prune",
    "forget_failed_job",
    "queue_work",
    "retry_failed_jobs",
    "seed_load",
]
