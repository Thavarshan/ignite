"""Adapter for OpenAI's hosted API.

The implementation uses the standard OpenAI endpoint configuration.
"""

from typing import ClassVar

from ignite.app.ai.providers.openai_protocol_adapter import (
    OpenAIProtocolAdapter,
)


class OpenAIProviderAdapter(OpenAIProtocolAdapter):
    """Create models using the OpenAI provider configuration.

    Chat and embedding clients share the provider's validated settings.
    """

    provider_id: ClassVar[str] = "openai"
    config_path: ClassVar[str] = "ai.openai"
