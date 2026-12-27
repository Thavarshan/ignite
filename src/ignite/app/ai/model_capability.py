"""Supported model capabilities.

This module defines model capabilities exposed to application code.
"""

from enum import StrEnum


class ModelCapability(StrEnum):
    """A model operation or input mode.

    Catalog metadata uses these values for capability-aware resolution.
    """

    CHAT = "chat"
    STRUCTURED_OUTPUT = "structured_output"
    STREAMING = "streaming"
    TOOL_CALLING = "tool_calling"
    VISION = "vision"
    EMBEDDINGS = "embeddings"
