"""OpenAI and OpenAI-compatible provider adapters.

Both adapters use the OpenAI API protocol but read independent settings.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar
from urllib.parse import urlsplit

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from pydantic import SecretStr

from ignite.app.ai.model_capability import ModelCapability
from ignite.app.exceptions.invalid_config_error import InvalidConfigError

if TYPE_CHECKING:
    from langchain_core.embeddings import Embeddings
    from langchain_core.language_models.chat_models import BaseChatModel

    from ignite.app.ai.model_definition import ModelDefinition
    from ignite.app.support.repository import Config


class _OpenAIProtocolAdapter:
    """Share OpenAI-protocol client construction between adapters.

    Concrete subclasses provide distinct provider configuration paths.
    """

    provider_id: ClassVar[str]
    config_path: ClassVar[str]
    capabilities: ClassVar[frozenset[ModelCapability]] = frozenset(
        {
            ModelCapability.CHAT,
            ModelCapability.STRUCTURED_OUTPUT,
            ModelCapability.STREAMING,
            ModelCapability.TOOL_CALLING,
            ModelCapability.VISION,
            ModelCapability.EMBEDDINGS,
        },
    )

    def create_chat_model(
        self,
        definition: ModelDefinition,
        config: Config,
    ) -> BaseChatModel:
        """Create a chat client with model and provider settings.

        Args:
            definition: Catalog model and request parameter settings.
            config: Application configuration with credentials and endpoint.

        Returns:
            A configured LangChain chat client.
        """
        settings = _settings(config, self.config_path)
        return ChatOpenAI(
            model=definition.id,
            api_key=SecretStr(settings.api_key),
            base_url=settings.base_url,
            temperature=(
                definition.parameters.temperature
                if definition.parameters.temperature is not None
                else config.get_float(f"{self.config_path}.temperature", 0.0)
            ),
            max_completion_tokens=(
                definition.parameters.max_output_tokens
                if definition.parameters.max_output_tokens is not None
                else config.get_int(f"{self.config_path}.max_tokens", 2048)
            ),
            timeout=settings.timeout_seconds,
            max_retries=settings.max_retries,
        )

    def create_embedding_model(
        self,
        definition: ModelDefinition,
        config: Config,
    ) -> Embeddings:
        """Create an embedding client with independent provider settings.

        Args:
            definition: Catalog model selected for embedding.
            config: Application configuration with credentials and endpoint.

        Returns:
            A configured LangChain embedding client.
        """
        settings = _settings(config, self.config_path)
        return OpenAIEmbeddings.model_validate(
            {
                "model": definition.id,
                "api_key": SecretStr(settings.api_key),
                "base_url": settings.base_url,
                "timeout": settings.timeout_seconds,
                "max_retries": settings.max_retries,
            },
        )


class OpenAIProviderAdapter(_OpenAIProtocolAdapter):
    """Create models through OpenAI's hosted API.

    Credentials and host policy come from the OpenAI settings section.
    """

    provider_id: ClassVar[str] = "openai"
    config_path: ClassVar[str] = "ai.openai"


class OpenAICompatibleAdapter(_OpenAIProtocolAdapter):
    """Create models through a separately configured compatible endpoint.

    Its credentials and allowlist are isolated from OpenAI's configuration.
    """

    provider_id: ClassVar[str] = "openai-compatible"
    config_path: ClassVar[str] = "ai.openai_compatible"


class _ProviderSettings:
    """Validated, non-logged connection settings for one provider.

    Secret values are excluded from the representation and diagnostics.
    """

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        timeout_seconds: float,
        max_retries: int,
    ) -> None:
        """Store validated settings for client construction.

        Args:
            api_key: Provider credential.
            base_url: Validated HTTPS endpoint.
            timeout_seconds: Positive request timeout.
            max_retries: Non-negative retry limit.
        """
        self.api_key = api_key
        self.base_url = base_url
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries


def _settings(config: Config, path: str) -> _ProviderSettings:
    """Read provider settings and enforce the outbound host allowlist."""
    raw_url = config.require_str(f"{path}.base_url")
    parsed = urlsplit(raw_url)
    allowed_hosts = _allowed_hosts(config, path)
    if not _provider_url_is_allowed(parsed, allowed_hosts):
        raise InvalidConfigError(
            key=f"{path}.base_url",
            reason="must use HTTPS and an explicitly allowed host.",
        )
    timeout = config.get_float(f"{path}.timeout_seconds", 30.0)
    retries = config.get_int(f"{path}.max_retries", 1)
    if timeout <= 0:
        raise InvalidConfigError(
            key=f"{path}.timeout_seconds",
            reason="must be greater than zero.",
        )
    if retries < 0:
        raise InvalidConfigError(
            key=f"{path}.max_retries",
            reason="must be zero or greater.",
        )
    return _ProviderSettings(
        api_key=config.get_str(f"{path}.api_key"),
        base_url=raw_url.rstrip("/"),
        timeout_seconds=timeout,
        max_retries=retries,
    )


def _provider_url_is_allowed(parsed: object, allowed_hosts: set[str]) -> bool:
    """Check URL scheme, host, port and user-supplied URL components."""
    hostname = (getattr(parsed, "hostname", None) or "").lower().rstrip(".")
    return all(
        (
            getattr(parsed, "scheme", None) == "https",
            _uses_default_https_port(parsed),
            hostname in allowed_hosts,
            getattr(parsed, "username", None) is None,
            getattr(parsed, "password", None) is None,
            not getattr(parsed, "query", ""),
            not getattr(parsed, "fragment", ""),
        ),
    )


def _uses_default_https_port(parsed: object) -> bool:
    """Allow implicit HTTPS port or explicit port 443 only."""
    try:
        return getattr(parsed, "port", None) in (None, 443)
    except ValueError:
        return False


def _allowed_hosts(config: Config, path: str) -> set[str]:
    """Return normalized exact hosts configured for one provider."""
    fallback = "api.openai.com" if path == "ai.openai" else ""
    raw_hosts = config.get(f"{path}.allowed_hosts", fallback)
    entries = raw_hosts.split(",") if isinstance(raw_hosts, str) else raw_hosts
    return {
        str(host).strip().lower().rstrip(".")
        for host in entries
        if str(host).strip()
    }
