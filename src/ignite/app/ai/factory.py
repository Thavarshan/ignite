"""LangChain chat model factory.

This module implements the langChain chat model factory.
"""

from urllib.parse import urlsplit

from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from ignite.app.ai.cached_chat_model import CachedChatModel
from ignite.app.ai.chat_model import LangChainChatModel
from ignite.app.ai.model_catalog import ModelCatalog
from ignite.app.ai.safety import AiSafety
from ignite.app.contracts.cache import Cache
from ignite.app.contracts.chat_model import ChatModel
from ignite.app.contracts.chat_model_factory import ChatModelFactory
from ignite.app.exceptions.invalid_config_error import InvalidConfigError
from ignite.app.support.repository import Config


class LangChainChatModelFactory(ChatModelFactory):
    """Create LangChain chat models for configured model identifiers.

    Attributes:
        _config: Application configuration.
        _catalog: Model catalog.
        _cache: Cache holding chat completions, when configured.
        _ai_ttl: Lifetime of cached completions in seconds.
    """

    def __init__(
        self,
        config: Config,
        catalog: ModelCatalog,
        cache: Cache | None = None,
        ai_ttl: int = 3600,
    ) -> None:
        """Store the configuration, model catalog and cache.

        Args:
            config: Application configuration.
            catalog: Model catalog.
            cache: Cache holding chat completions, when configured.
            ai_ttl: Lifetime of cached completions in seconds.
        """
        self._config = config
        self._catalog = catalog
        self._cache = cache
        self._ai_ttl = ai_ttl

    def create(
        self,
        model: str | None = None,
        *,
        owner: int,
    ) -> ChatModel:
        """Return the chat model for ``model`` or the configured default.

        Args:
            model: Model name.
            owner: Identifier of the user the completions belong to.

        Returns:
            The chat model for ``model`` or the configured default.
        """
        model_id = self._catalog.resolve(model)
        base_url = self._allowed_base_url()
        safety = AiSafety(self._config)

        chat_model = LangChainChatModel(
            ChatOpenAI(
                model=model_id,
                api_key=SecretStr(self._config.get_str("ai.openai.api_key")),
                base_url=base_url,
                temperature=self._config.require_float("ai.openai.temperature"),
                timeout=self._config.get_float(
                    "ai.openai.timeout_seconds",
                    30.0,
                ),
                max_completion_tokens=self._config.get_int(
                    "ai.openai.max_tokens",
                    2048,
                ),
                max_retries=1,
            ),
            safety=safety,
        )
        if self._cache is None:
            return chat_model
        temperature = self._config.get_float("ai.openai.temperature")
        return CachedChatModel(
            chat_model,
            self._cache,
            namespace=f"{owner}:{model_id}:{temperature}",
            ttl=self._ai_ttl,
            safety=safety,
        )

    def _allowed_base_url(self) -> str:
        """Require the provider URL to match an exact host allowlist."""
        raw_url = self._config.require_str("ai.openai.base_url")
        parsed = urlsplit(raw_url)
        if not _provider_url_is_allowed(
            parsed,
            self._configured_hosts(),
        ):
            raise InvalidConfigError(
                key="ai.openai.base_url",
                reason="must use HTTPS and an explicitly allowed host.",
            )
        return raw_url.rstrip("/")

    def _configured_hosts(self) -> set[str]:
        """Return normalized exact provider hosts from application config."""
        raw_hosts = self._config.get(
            "ai.openai.allowed_hosts",
            "api.openai.com",
        )
        if isinstance(raw_hosts, str):
            entries = raw_hosts.split(",")
        else:
            entries = raw_hosts
        return {
            str(host).strip().lower().rstrip(".")
            for host in entries
            if str(host).strip()
        }


def _provider_url_is_allowed(parsed: object, hosts: set[str]) -> bool:
    """Check URL scheme, host, port and user-supplied URL components."""
    return (
        _uses_https(parsed)
        and _uses_allowed_port(parsed)
        and _uses_allowlisted_host(parsed, hosts)
        and _has_no_credentials_or_query(parsed)
    )


def _uses_https(parsed: object) -> bool:
    """Require the provider destination to use HTTPS."""
    return getattr(parsed, "scheme", None) == "https"


def _uses_allowed_port(parsed: object) -> bool:
    """Allow only the default HTTPS port."""
    try:
        return getattr(parsed, "port", None) in (None, 443)
    except ValueError:
        return False


def _uses_allowlisted_host(parsed: object, hosts: set[str]) -> bool:
    """Require an exact match with a configured hostname."""
    hostname = (getattr(parsed, "hostname", None) or "").lower().rstrip(".")
    return hostname in hosts


def _has_no_credentials_or_query(parsed: object) -> bool:
    """Reject URL credentials, query strings and fragments."""
    return (
        getattr(parsed, "username", None) is None
        and getattr(parsed, "password", None) is None
        and not getattr(parsed, "query", "")
        and not getattr(parsed, "fragment", "")
    )
