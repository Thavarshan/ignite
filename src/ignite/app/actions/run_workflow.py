"""Run workflow action.

This module implements the run workflow action.
"""

import math
from datetime import UTC, datetime, timedelta
from uuid import UUID

from ignite.app.ai.models.model_capability import ModelCapability
from ignite.app.ai.models.model_catalog import ModelCatalog
from ignite.app.ai.providers.model_provider_registry import (
    ModelProviderRegistry,
)
from ignite.app.ai.security.ai_safety import AiSafety
from ignite.app.contracts.job_dispatcher import (
    JobDispatcher,
)
from ignite.app.contracts.rate_limit import RateLimiter
from ignite.app.contracts.workflow_manager import WorkflowManager
from ignite.app.enums.workflow_purpose import WorkflowPurpose
from ignite.app.exceptions.quota_exceeded_error import QuotaExceededError
from ignite.app.jobs.run_workflow import RunWorkflowJob
from ignite.app.support.repository import Config


class RunWorkflowAction:
    """Queue an AI workflow run from values supplied by any delivery layer.

    Attributes:
        jobs: Jobs to dispatch.
        workflows: Workflow manager that records runs.
        catalog: Model catalog used to validate requested models.
        limiter: Rate limiter counting each user's runs.
        config: Application configuration holding the allowance.
    """

    def __init__(
        self,
        jobs: JobDispatcher,
        workflows: WorkflowManager,
        catalog: ModelCatalog,
        limiter: RateLimiter,
        config: Config,
        registry: ModelProviderRegistry,
    ) -> None:
        """Store the job dispatcher, workflow manager and model catalog.

        Args:
            jobs: Jobs to dispatch.
            workflows: Workflow manager that records runs.
            catalog: Model catalog used to validate requested models.
            limiter: Rate limiter counting each user's runs.
            config: Application configuration holding the allowance.
            registry: Registered model provider adapters.
        """
        self.jobs: JobDispatcher = jobs
        self.workflows: WorkflowManager = workflows
        self.catalog: ModelCatalog = catalog
        self.limiter: RateLimiter = limiter
        self.config: Config = config
        self.model_providers = registry
        self.safety = AiSafety(config)

    async def execute(  # noqa: PLR0913
        self,
        *,
        prompt: str,
        model: str | None = None,
        user_id: int,
        idempotency_key: str | None = None,
        purpose: WorkflowPurpose = WorkflowPurpose.PROMPT,
        input_data: dict[str, object] | None = None,
        ticket_id: int | None = None,
        conversation_id: int | None = None,
        prompt_version: str = "1",
    ) -> UUID:
        """Record and queue the workflow, returning its run identifier.

        A repeated ``idempotency_key`` for the same user returns the run that
        the first request created, without queuing a second job.

        Args:
            prompt: Prompt text sent to the model.
            model: Model name.
            user_id: Identifier of the user.
            idempotency_key: Client key making repeated requests idempotent.
            purpose: Operation performed by the workflow.
            input_data: Structured, JSON-compatible input fields.
            ticket_id: Authorized support ticket context.
            conversation_id: Private ticket conversation context.
            prompt_version: Version of the prompt/template contract.

        Returns:
            The identifier of the new or previously created run.

        Raises:
            QuotaExceededError: When the user has used their runs or tokens
                for the current window. A repeated ``idempotency_key`` is
                answered without counting against either.
        """
        prompt = self.safety.prepare_input(prompt)
        purpose = WorkflowPurpose(purpose)
        idempotency_scope = (
            "prompt"
            if purpose == WorkflowPurpose.PROMPT and ticket_id is None
            else f"{purpose.value}:ticket:{ticket_id or 'none'}"
        )
        definition = self.catalog.resolve_definition(
            model,
            capability=ModelCapability.CHAT,
        )
        self.model_providers.validate(
            definition.provider,
            definition.id,
            ModelCapability.CHAT,
        )
        model_id = definition.id
        if idempotency_key is not None:
            replay = await self.workflows.find_by_idempotency_key(
                user_id,
                idempotency_key,
                idempotency_scope,
            )
            if replay is not None:
                return replay.id
        await self._enforce_quota(user_id)
        record, created = await self.workflows.reserve(
            user_id=user_id,
            prompt=prompt,
            model=model_id,
            provider=definition.provider,
            purpose=purpose.value,
            input_data=input_data,
            ticket_id=ticket_id,
            conversation_id=conversation_id,
            prompt_version=prompt_version,
            idempotency_scope=idempotency_scope,
            idempotency_key=idempotency_key,
        )
        if created:
            job_id = await self.jobs.dispatch(
                RunWorkflowJob(
                    run_id=record.id,
                    user_id=user_id,
                    correlation_id=record.correlation_id or record.id,
                ),
            )
            await self.workflows.record_job(record.id, job_id)
        return record.id

    async def _enforce_quota(self, user_id: int) -> None:
        """Count a run against ``user_id``'s allowance, or refuse it.

        A limit of ``0`` switches that limit off.

        Args:
            user_id: Identifier of the user starting the run.

        Raises:
            QuotaExceededError: When the token or run allowance is used up.
        """
        window = self.config.require_float("ai.quota.window_seconds")
        retry_after = math.ceil(window)
        max_tokens = self.config.require_int("ai.quota.max_tokens")
        if max_tokens > 0:
            used = await self.workflows.tokens_since(
                user_id,
                datetime.now(UTC) - timedelta(seconds=window),
            )
            if used >= max_tokens:
                raise QuotaExceededError(retry_after=retry_after)
        max_runs = self.config.require_int("ai.quota.max_runs")
        if max_runs > 0 and not await self.limiter.hit(
            f"ai-runs:{user_id}",
            max_runs,
            window,
        ):
            raise QuotaExceededError(retry_after=retry_after)
