"""LangChain chat model factory.

This module implements the langChain chat model factory.
"""

from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from ignite.app.ai.cached_chat_model import CachedChatModel
from ignite.app.ai.chat_model import LangChainChatModel
from ignite.app.ai.model_catalog import ModelCatalog
from ignite.app.contracts.cache import Cache
from ignite.app.contracts.chat_model import ChatModel
from ignite.app.contracts.chat_model_factory import ChatModelFactory
from ignite.app.exceptions.invalid_model_error import InvalidModelError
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
        model_id = model if model is not None else self._catalog.default
        available = {entry.id for entry in self._catalog.all()}
        if model_id is None or model_id not in available:
            raise InvalidModelError(model_id or "")

        chat_model = LangChainChatModel(
            ChatOpenAI(
                model=model_id,
                api_key=SecretStr(self._config.get_str("ai.openai.api_key")),
                base_url=self._config.require_str("ai.openai.base_url"),
                temperature=self._config.require_float("ai.openai.temperature"),
            ),
        )
        if self._cache is None:
            return chat_model
        temperature = self._config.get_float("ai.openai.temperature")
        return CachedChatModel(
            chat_model,
            self._cache,
            namespace=f"{owner}:{model_id}:{temperature}",
            ttl=self._ai_ttl,
        )
