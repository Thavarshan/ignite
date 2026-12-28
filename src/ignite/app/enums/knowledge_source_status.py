"""Lifecycle states for a registered knowledge source.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from enum import StrEnum


class KnowledgeSourceStatus(StrEnum):
    """State of a source's latest content snapshot.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    PENDING = "pending"
    READY = "ready"
    FAILED = "failed"
    DISABLED = "disabled"
