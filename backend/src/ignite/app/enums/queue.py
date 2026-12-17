"""Queue name enum.

This module implements the names of the queues jobs are dispatched to.
Workers select a queue by name, and failed jobs store it.
"""

from enum import StrEnum


class Queue(StrEnum):
    """A named queue that jobs are dispatched to.

    Attributes:
        DEFAULT: Queue used by jobs that do not choose one.
        AI: Queue for AI workflow runs.
        MAIL: Queue for transactional email.
    """

    DEFAULT = "default"
    AI = "ai"
    MAIL = "mail"
