"""Adapter for OpenAI-compatible API endpoints.

This adapter uses settings kept separate from the hosted OpenAI provider.
"""

from typing import ClassVar

from ignite.app.ai.providers.openai_protocol_adapter import (
    OpenAIProtocolAdapter,
)


class OpenAICompatibleAdapter(OpenAIProtocolAdapter):
    """Create models using isolated compatible-provider configuration.

    The shared protocol implementation reads only compatible-provider settings.
    """

    provider_id: ClassVar[str] = "openai-compatible"
    config_path: ClassVar[str] = "ai.openai_compatible"
