"""Supported knowledge-source registration types.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from enum import StrEnum


class KnowledgeSourceType(StrEnum):
    """Origin type for manually supplied, uploaded, or remote content.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    MANUAL = "manual"
    UPLOAD = "upload"
    URL = "url"
