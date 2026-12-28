"""AI service provider.

This module implements the AI service provider.
"""

from dishka import Provider, Scope

from ignite.app.ai.factories.langchain_chat_model_factory import (
    LangChainChatModelFactory,
)
from ignite.app.ai.factories.langchain_embedding_model_factory import (
    LangChainEmbeddingModelFactory,
)
from ignite.app.ai.models.model_catalog import ModelCatalog
from ignite.app.ai.providers.model_provider_registry import (
    ModelProviderRegistry,
    default_model_provider_registry,
)
from ignite.app.ai.security.ai_safety import AiSafety
from ignite.app.contracts.cache import Cache
from ignite.app.contracts.chat_model_factory import (
    ChatModelFactory,
)
from ignite.app.contracts.embedding_model_factory import EmbeddingModelFactory
from ignite.app.contracts.workflow_manager import WorkflowManager
from ignite.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from ignite.app.contracts.workflow_runner import (
    WorkflowRunner,
)
from ignite.app.repositories.workflow_run import SqlWorkflowRunRepository
from ignite.app.services.workflow import WorkflowService
from ignite.app.support.repository import Config


class AiServiceProvider(Provider):
    """Bind chat models and workflow execution.

    The chat models and workflow execution is bound.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(default_model_provider_registry, scope=Scope.APP)
        self.provide(self.chat_model_factory, scope=Scope.APP)
        self.provide(self.embedding_model_factory, scope=Scope.APP)
        self.provide(SqlWorkflowRunRepository, scope=Scope.REQUEST)
        self.provide(self.workflow_run_repository, scope=Scope.REQUEST)
        self.provide(self.workflow_service, scope=Scope.REQUEST)
        self.provide(self.workflow_runner, scope=Scope.REQUEST)
        self.provide(self.workflow_manager, scope=Scope.REQUEST)

    def chat_model_factory(
        self,
        config: Config,
        catalog: ModelCatalog,
        cache: Cache,
        registry: ModelProviderRegistry,
    ) -> ChatModelFactory:
        """Expose the LangChain factory through its contract.

        Args:
            config: Application configuration.
            catalog: Model catalog.
            cache: Cache holding chat completions.
            registry: Registered model provider adapters.

        Returns:
            The LangChain factory through its contract.
        """
        return LangChainChatModelFactory(
            config,
            catalog,
            cache=cache,
            ai_ttl=config.require_int("cache.ai_ttl"),
            registry=registry,
        )

    def embedding_model_factory(
        self,
        config: Config,
        catalog: ModelCatalog,
        registry: ModelProviderRegistry,
    ) -> EmbeddingModelFactory:
        """Expose provider-aware embeddings through the app contract.

        Args:
            config: Application configuration.
            catalog: Configured model catalog.
            registry: Registered model provider adapters.

        Returns:
            An embedding factory bound to the registered providers.
        """
        return LangChainEmbeddingModelFactory(config, catalog, registry)

    def workflow_run_repository(
        self,
        repository: SqlWorkflowRunRepository,
    ) -> WorkflowRunRepository:
        """Expose the SQL workflow run repository through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL workflow run repository through its contract.
        """
        return repository

    def workflow_service(
        self,
        models: ChatModelFactory,
        repository: SqlWorkflowRunRepository,
        config: Config,
    ) -> WorkflowService:
        """Build workflow execution with configured safety controls.

        Returns:
            Workflow service with safety and retention settings enabled.
        """
        return WorkflowService(
            models,
            repository,
            safety=AiSafety(config),
        )

    def workflow_manager(self, service: WorkflowService) -> WorkflowManager:
        """Expose the workflow service through the manager contract.

        Args:
            service: Workflow service supplied by the caller.

        Returns:
            The workflow service through the manager contract.
        """
        return service

    def workflow_runner(self, service: WorkflowService) -> WorkflowRunner:
        """Expose the workflow service through its contract.

        Args:
            service: Workflow service supplied by the caller.

        Returns:
            The workflow service through its contract.
        """
        return service
