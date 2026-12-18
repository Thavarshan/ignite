"""Tests for AI chat models, workflow graphs and runs."""

# LangGraph compiled-graph types are partially unknown under strict mode.

from __future__ import annotations

from asyncio import CancelledError
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, cast
from uuid import UUID, uuid4

import pytest
from langchain_core.language_models.fake_chat_models import (
    GenericFakeChatModel,
)
from langchain_core.messages import AIMessage
from langgraph.errors import NodeCancelledError

from ignite.app.actions.run_workflow import RunWorkflowAction
from ignite.app.ai import (
    LangChainChatModel,
    LangChainChatModelFactory,
    build_workflow_graph,
)
from ignite.app.ai.cached_chat_model import CachedChatModel
from ignite.app.ai.model_catalog import ModelCatalog
from ignite.app.cache.drivers import MemoryCache
from ignite.app.enums.workflow_run_status import WorkflowRunStatus
from ignite.app.exceptions import (
    InvalidModelError,
    QuotaExceededError,
    WorkflowRunNotFoundError,
)
from ignite.app.http.controllers.workflow import WorkflowController
from ignite.app.http.requests.run_workflow import RunWorkflowRequest
from ignite.app.jobs import RunWorkflowJob
from ignite.app.models.user import User
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.policies import WorkflowRunPolicy
from ignite.app.repositories.workflow_run import SqlWorkflowRunRepository
from ignite.app.services.workflow import WorkflowService
from ignite.app.support.repository import Config
from tests.unit.fakes import (
    MemoryRateLimiter,
    RecordingDispatcher,
    RecordingJobDispatcher,
    StubWorkflowRunRepository,
    build_user_service,
)
from tests.unit.fakes.fake_chat_model import FakeChatModel
from tests.unit.fakes.fake_chat_model_factory import FakeChatModelFactory
from tests.unit.fakes.stub_message_model import StubMessageModel

if TYPE_CHECKING:
    from langchain_core.language_models.chat_models import BaseChatModel
    from sqlalchemy.ext.asyncio import AsyncSession

    from ignite.app.contracts.workflow_manager import WorkflowManager
    from ignite.app.contracts.workflow_run_repository import (
        WorkflowRunRepository,
    )


def ai_config(*, max_runs: int = 100, max_tokens: int = 1000) -> Config:
    """Provide configuration with a test API key and one catalog model."""
    return Config(
        {
            "ai": {
                "openai": {
                    "api_key": "test-key",
                    "base_url": "https://api.openai.com/v1",
                    "temperature": 0,
                },
                "quota": {
                    "window_seconds": 86400,
                    "max_runs": max_runs,
                    "max_tokens": max_tokens,
                },
            },
            "models": {
                "default": "gpt-4o-mini",
                "catalog": [
                    {"id": "gpt-4o-mini", "provider": "openai"},
                    {"id": "gpt-4o", "provider": "openai"},
                ],
            },
        },
    )


async def create_owner(session: AsyncSession) -> int:
    """Persist a user to own workflow runs and return its identifier."""
    user = await build_user_service(session, RecordingDispatcher()).create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    return user.id


async def test_workflow_graph_runs_respond_node() -> None:
    """Compile and invoke the workflow graph with a fake chat model."""
    # LangGraph's ``ainvoke`` is partially unknown; see ai/graph.py.
    graph: Any = build_workflow_graph(FakeChatModel())

    result = await graph.ainvoke({"prompt": "hello", "response": ""})

    assert result["response"] == "echo:hello"


async def test_workflow_service_runs_and_passes_model(
    session: AsyncSession,
) -> None:
    """Run the graph through the service and persist the outcome."""
    factory = FakeChatModelFactory()
    runs = SqlWorkflowRunRepository(session)
    run_id = uuid4()
    await runs.add(
        WorkflowRunRecord(
            id=run_id,
            user_id=await create_owner(session),
            status="queued",
            model="gpt-4o",
            prompt="hello",
        ),
    )
    service = WorkflowService(cast("Any", factory), runs)

    response = await service.run(prompt="hello", model="gpt-4o", run_id=run_id)

    assert response == "echo:hello"
    assert factory.models == ["gpt-4o"]
    assert factory.owners == [1]
    record = await runs.find(run_id)
    assert record is not None
    assert record.status == "completed"
    assert record.response == "echo:hello"


async def test_workflow_service_records_failures(
    session: AsyncSession,
) -> None:
    """Persist failures on the run record and re-raise them."""

    class FailingFactory:
        def create(
            self,
            model: str | None = None,
            *,
            owner: int,
        ) -> FakeChatModel:
            message = "no key"
            raise RuntimeError(message)

    runs = SqlWorkflowRunRepository(session)
    run_id = uuid4()
    await runs.add(
        WorkflowRunRecord(
            id=run_id,
            user_id=await create_owner(session),
            prompt="hello",
        ),
    )
    service = WorkflowService(
        cast("Any", FailingFactory()),
        runs,
    )

    with pytest.raises(RuntimeError, match="no key"):
        await service.run(prompt="hello", run_id=run_id)

    record = await runs.find(run_id)
    assert record is not None
    assert record.status == "failed"
    assert record.error is not None
    assert "RuntimeError" in record.error


async def test_workflow_service_rejects_unknown_runs(
    session: AsyncSession,
) -> None:
    """Raise when the run record does not exist."""
    service = WorkflowService(
        cast("Any", FakeChatModelFactory()),
        SqlWorkflowRunRepository(session),
    )

    with pytest.raises(WorkflowRunNotFoundError):
        await service.run(prompt="hello", run_id=uuid4())


async def test_langchain_chat_model_returns_text_content() -> None:
    """Return string message content unchanged."""
    model = LangChainChatModel(
        cast("BaseChatModel", StubMessageModel("hello")),
    )

    assert await model.complete("hi") == "hello"


async def test_langchain_chat_model_stringifies_block_content() -> None:
    """Return non-string message content as its string form."""
    content = [{"type": "text", "text": "hello"}]
    model = LangChainChatModel(
        cast("BaseChatModel", StubMessageModel(content)),
    )

    assert await model.complete("hi") == str(content)


def test_factory_creates_models_from_the_catalog() -> None:
    """Create chat models for the default and explicit catalog models."""
    config = ai_config()
    factory = LangChainChatModelFactory(config, ModelCatalog(config))

    assert isinstance(factory.create(owner=1), LangChainChatModel)
    assert isinstance(factory.create("gpt-4o", owner=1), LangChainChatModel)


def test_factory_rejects_unknown_models() -> None:
    """Raise for model identifiers missing from the catalog."""
    config = ai_config()
    factory = LangChainChatModelFactory(config, ModelCatalog(config))

    with pytest.raises(InvalidModelError, match="not available"):
        factory.create("unknown-model", owner=1)


def test_factory_rejects_missing_default_model() -> None:
    """Raise when no model is given and no default is configured."""
    config = Config(
        {
            "ai": {"openai": {"api_key": "test-key"}},
            "models": {"catalog": [{"id": "gpt-4o-mini"}]},
        },
    )
    factory = LangChainChatModelFactory(config, ModelCatalog(config))

    with pytest.raises(InvalidModelError, match="not available"):
        factory.create(owner=1)


async def test_run_workflow_job_runs_through_the_service() -> None:
    """Execute the job against a recording workflow service stub."""
    calls: list[tuple[str, str | None, UUID]] = []
    run_id = uuid4()

    class StubWorkflows:
        async def run(
            self,
            *,
            prompt: str,
            model: str | None = None,
            run_id: UUID,
        ) -> str:
            calls.append((prompt, model, run_id))
            return "done"

    job = RunWorkflowJob(
        prompt="hello",
        model="gpt-4o",
        run_id=run_id,
        user_id=1,
    )

    await job.handle(cast("WorkflowService", StubWorkflows()))

    assert calls == [("hello", "gpt-4o", run_id)]


def workflow_manager(runs: StubWorkflowRunRepository) -> WorkflowManager:
    """Build the workflow manager over a stub run repository."""
    return WorkflowService(
        cast("Any", None),
        cast("WorkflowRunRepository", runs),
    )


def workflow_action(
    jobs: RecordingJobDispatcher,
    runs: StubWorkflowRunRepository,
    *,
    max_runs: int = 100,
    max_tokens: int = 1000,
) -> RunWorkflowAction:
    """Build the run action with the given allowance."""
    config = ai_config(max_runs=max_runs, max_tokens=max_tokens)
    return RunWorkflowAction(
        jobs,
        workflow_manager(runs),
        ModelCatalog(config),
        MemoryRateLimiter(),
        config,
    )


async def test_run_workflow_action_dispatches_the_job() -> None:
    """Record the run, queue the job and return its identifier."""
    jobs = RecordingJobDispatcher()
    runs = StubWorkflowRunRepository()
    action = workflow_action(jobs, runs)

    run_id = await action.execute(
        prompt="hello",
        model="gpt-4o",
        user_id=1,
    )

    job, delay = jobs.jobs[0]
    assert isinstance(job, RunWorkflowJob)
    assert job.prompt == "hello"
    assert job.model == "gpt-4o"
    assert job.run_id == run_id
    assert job.user_id == 1
    assert job.queue == "ai"
    assert delay == 0.0
    assert runs.records[0].id == run_id
    assert runs.records[0].status == "queued"


async def test_run_workflow_action_resolves_and_validates_the_model() -> None:
    """Store the default model and reject models missing from the catalog."""
    jobs = RecordingJobDispatcher()
    runs = StubWorkflowRunRepository()
    action = workflow_action(jobs, runs)

    await action.execute(prompt="hello", user_id=1)
    assert runs.records[0].model == "gpt-4o-mini"

    with pytest.raises(InvalidModelError, match="not available"):
        await action.execute(prompt="hello", model="unknown-model", user_id=1)
    assert len(runs.records) == 1
    assert len(jobs.jobs) == 1


async def test_workflow_controller_queues_the_run() -> None:
    """Build the queued-run resource from the action result."""

    keys: list[str | None] = []

    class StubAction:
        async def execute(
            self,
            *,
            prompt: str,
            model: str | None = None,
            user_id: int,
            idempotency_key: str | None = None,
        ) -> UUID:
            keys.append(idempotency_key)
            return uuid4()

    request = RunWorkflowRequest(prompt="hello", model="gpt-4o")
    current = User(id=1, name="Ada", email="ada@example.com", password="hash")

    resource = await WorkflowController().store(
        request,
        current,
        cast("RunWorkflowAction", StubAction()),
        idempotency_key="retry-1",
    )

    assert resource.run_id
    assert keys == ["retry-1"]


async def test_workflow_controller_shows_owned_run() -> None:
    """Return the persisted run for its owner."""
    record = WorkflowRunRecord(
        id=uuid4(),
        user_id=1,
        status="completed",
        model="gpt-4o",
        prompt="hello",
        response="hi",
    )
    runs = StubWorkflowRunRepository(record)
    current = User(id=1, name="Ada", email="ada@example.com", password="hash")

    resource = await WorkflowController().show(
        record.id,
        current,
        workflow_manager(runs),
        WorkflowRunPolicy(),
    )

    assert resource.status == "completed"
    assert resource.response == "hi"


async def test_workflow_controller_rejects_missing_runs() -> None:
    """Raise not-found when the run does not exist."""
    current = User(id=1, name="Ada", email="ada@example.com", password="hash")

    with pytest.raises(WorkflowRunNotFoundError):
        await WorkflowController().show(
            uuid4(),
            current,
            workflow_manager(StubWorkflowRunRepository()),
            WorkflowRunPolicy(),
        )


async def test_completed_run_is_not_billed_again(
    session: AsyncSession,
) -> None:
    """Return the stored response for a run that already completed."""
    factory = FakeChatModelFactory()
    runs = SqlWorkflowRunRepository(session)
    run_id = uuid4()
    await runs.add(
        WorkflowRunRecord(
            id=run_id,
            user_id=await create_owner(session),
            status="completed",
            prompt="hello",
            response="stored",
        ),
    )
    service = WorkflowService(cast("Any", factory), runs)

    response = await service.run(prompt="hello", run_id=run_id)

    assert response == "stored"
    assert factory.models == []


async def test_cancelled_run_is_recorded_as_failed(
    session: AsyncSession,
) -> None:
    """Mark a run failed when a job timeout cancels it."""

    class CancellingModel(FakeChatModel):
        async def complete(self, prompt: str) -> str:
            raise CancelledError

    class CancellingFactory:
        def create(
            self,
            model: str | None = None,
            *,
            owner: int,
        ) -> CancellingModel:
            return CancellingModel()

    runs = SqlWorkflowRunRepository(session)
    run_id = uuid4()
    owner_id = await create_owner(session)
    await runs.add(
        WorkflowRunRecord(id=run_id, user_id=owner_id, prompt="hello")
    )
    service = WorkflowService(cast("Any", CancellingFactory()), runs)

    with pytest.raises(NodeCancelledError):
        await service.run(prompt="hello", run_id=run_id)

    record = await runs.find(run_id)
    assert record is not None
    assert record.status == "failed"


async def test_cached_completions_are_isolated_per_namespace() -> None:
    """Serve a cached completion only to the namespace that stored it."""
    cache = MemoryCache()
    first = CachedChatModel(FakeChatModel(), cache, namespace="1:gpt-4o:0")
    second = CachedChatModel(FakeChatModel(), cache, namespace="2:gpt-4o:0")

    assert await first.complete("hello") == "echo:hello"

    class Counting(FakeChatModel):
        calls: int = 0

        async def complete(self, prompt: str) -> str:
            Counting.calls += 1
            return await super().complete(prompt)

    other = CachedChatModel(Counting(), cache, namespace="2:gpt-4o:0")
    assert await other.complete("hello") == "echo:hello"
    assert Counting.calls == 1
    assert await second.complete("hello") == "echo:hello"


async def test_deleting_a_user_removes_their_workflow_runs(
    session: AsyncSession,
) -> None:
    """Cascade user deletion to the workflow runs they own."""
    dispatcher = RecordingDispatcher()
    users = build_user_service(session, dispatcher)
    owner = await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    runs = SqlWorkflowRunRepository(session)
    run_id = uuid4()
    await runs.add(WorkflowRunRecord(id=run_id, user_id=owner.id, prompt="hi"))

    await users.delete(owner.id)

    assert await runs.find(run_id) is None


async def test_run_workflow_replays_the_run_for_a_repeated_key() -> None:
    """Return the first run and queue one job for a repeated idempotency key."""
    jobs = RecordingJobDispatcher()
    runs = StubWorkflowRunRepository()
    action = workflow_action(jobs, runs)

    first = await action.execute(
        prompt="hello",
        model="gpt-4o",
        user_id=1,
        idempotency_key="retry-1",
    )
    second = await action.execute(
        prompt="hello",
        model="gpt-4o",
        user_id=1,
        idempotency_key="retry-1",
    )

    assert first == second
    assert len(runs.records) == 1
    assert len(jobs.jobs) == 1


async def test_run_workflow_keys_are_scoped_to_the_user() -> None:
    """Treat the same key from two users as two independent runs."""
    jobs = RecordingJobDispatcher()
    runs = StubWorkflowRunRepository()
    action = workflow_action(jobs, runs)

    first = await action.execute(
        prompt="hello",
        model="gpt-4o",
        user_id=1,
        idempotency_key="retry-1",
    )
    second = await action.execute(
        prompt="hello",
        model="gpt-4o",
        user_id=2,
        idempotency_key="retry-1",
    )

    assert first != second
    assert len(runs.records) == 2
    assert len(jobs.jobs) == 2


async def test_add_or_find_returns_existing_run_for_same_key(
    session: AsyncSession,
) -> None:
    """Keep one stored run per user and idempotency key."""
    user_id = await create_owner(session)
    runs = SqlWorkflowRunRepository(session)

    stored, created = await runs.add_or_find(
        WorkflowRunRecord(
            id=uuid4(),
            user_id=user_id,
            status=WorkflowRunStatus.QUEUED,
            model="gpt-4o",
            prompt="hello",
            idempotency_key="retry-1",
        ),
    )
    again, created_again = await runs.add_or_find(
        WorkflowRunRecord(
            id=uuid4(),
            user_id=user_id,
            status=WorkflowRunStatus.QUEUED,
            model="gpt-4o",
            prompt="hello",
            idempotency_key="retry-1",
        ),
    )

    assert created is True
    assert created_again is False
    assert again.id == stored.id


async def test_workflow_service_marks_interrupted_runs_failed(
    session: AsyncSession,
) -> None:
    """Mark a run left running by a dead worker failed, without a model call."""
    user_id = await create_owner(session)
    runs = SqlWorkflowRunRepository(session)
    run = await runs.add(
        WorkflowRunRecord(
            id=uuid4(),
            user_id=user_id,
            status=WorkflowRunStatus.RUNNING,
            model="gpt-4o",
            prompt="hello",
        ),
    )
    factory = FakeChatModelFactory()
    service = WorkflowService(cast("Any", factory), runs)

    response = await service.run(prompt="hello", run_id=run.id)

    assert response == ""
    assert factory.models == []
    assert run.status == WorkflowRunStatus.FAILED
    assert run.error is not None
    assert run.error.startswith("Interrupted")


async def test_run_workflow_refuses_runs_over_the_allowance() -> None:
    """Refuse a run once the user has used their runs for the window."""
    jobs = RecordingJobDispatcher()
    runs = StubWorkflowRunRepository()
    action = workflow_action(jobs, runs, max_runs=2)

    await action.execute(prompt="one", user_id=1)
    await action.execute(prompt="two", user_id=1)
    with pytest.raises(QuotaExceededError) as refused:
        await action.execute(prompt="three", user_id=1)

    assert refused.value.status_code == 429
    assert refused.value.code == "quota_exceeded"
    assert refused.value.headers == {"Retry-After": "86400"}
    assert len(runs.records) == 2
    assert len(jobs.jobs) == 2


async def test_run_workflow_allowance_is_per_user() -> None:
    """Count one user's runs apart from another's."""
    runs = StubWorkflowRunRepository()
    action = workflow_action(RecordingJobDispatcher(), runs, max_runs=1)

    await action.execute(prompt="mine", user_id=1)
    await action.execute(prompt="theirs", user_id=2)

    with pytest.raises(QuotaExceededError):
        await action.execute(prompt="again", user_id=1)


async def test_run_workflow_replays_do_not_use_the_allowance() -> None:
    """Answer a repeated idempotency key without counting another run."""
    jobs = RecordingJobDispatcher()
    runs = StubWorkflowRunRepository()
    action = workflow_action(jobs, runs, max_runs=1)

    first = await action.execute(prompt="hi", user_id=1, idempotency_key="k")
    replay = await action.execute(prompt="hi", user_id=1, idempotency_key="k")

    assert replay == first
    with pytest.raises(QuotaExceededError):
        await action.execute(prompt="new", user_id=1, idempotency_key="other")


async def test_run_workflow_refuses_users_over_the_token_allowance() -> None:
    """Refuse a run when the tokens used in the window reach the limit."""
    runs = StubWorkflowRunRepository()
    runs.records.append(
        WorkflowRunRecord(
            id=uuid4(),
            user_id=1,
            prompt="big",
            input_tokens=600,
            output_tokens=400,
        ),
    )
    action = workflow_action(RecordingJobDispatcher(), runs, max_tokens=1000)

    with pytest.raises(QuotaExceededError):
        await action.execute(prompt="more", user_id=1)

    await action.execute(prompt="fresh user", user_id=2)


async def test_run_workflow_allowance_limits_of_zero_switch_off() -> None:
    """Treat a limit of 0 as no limit."""
    runs = StubWorkflowRunRepository()
    runs.records.append(
        WorkflowRunRecord(
            id=uuid4(),
            user_id=1,
            prompt="big",
            input_tokens=10**9,
        ),
    )
    action = workflow_action(
        RecordingJobDispatcher(),
        runs,
        max_runs=0,
        max_tokens=0,
    )

    for _ in range(5):
        await action.execute(prompt="go", user_id=1)

    assert len(runs.records) == 6


class UsageModelFactory:
    """Chat model factory whose model reports token usage."""

    def create(
        self,
        model: str | None = None,
        *,
        owner: int,
    ) -> LangChainChatModel:
        """Return a model answering with fixed token usage."""
        message = AIMessage(
            content="hello",
            usage_metadata={
                "input_tokens": 7,
                "output_tokens": 3,
                "total_tokens": 10,
            },
            response_metadata={"model_name": "fake-model"},
        )
        return LangChainChatModel(
            GenericFakeChatModel(messages=iter([message])),
        )


async def test_workflow_service_records_token_usage(
    session: AsyncSession,
) -> None:
    """Store the tokens the model reported on the run."""
    runs = SqlWorkflowRunRepository(session)
    run_id = uuid4()
    await runs.add(
        WorkflowRunRecord(
            id=run_id,
            user_id=await create_owner(session),
            prompt="hi",
        ),
    )
    service = WorkflowService(cast("Any", UsageModelFactory()), runs)

    assert await service.run(prompt="hi", run_id=run_id) == "hello"

    record = await runs.find(run_id)
    assert record is not None
    assert (record.input_tokens, record.output_tokens) == (7, 3)


async def test_workflow_service_records_zero_usage_without_a_model_call(
    session: AsyncSession,
) -> None:
    """Record no tokens for a run the model was never asked about."""
    runs = SqlWorkflowRunRepository(session)
    run_id = uuid4()
    await runs.add(
        WorkflowRunRecord(
            id=run_id,
            user_id=await create_owner(session),
            prompt="hi",
        ),
    )
    service = WorkflowService(cast("Any", FakeChatModelFactory()), runs)

    await service.run(prompt="hi", run_id=run_id)

    record = await runs.find(run_id)
    assert record is not None
    assert (record.input_tokens, record.output_tokens) == (0, 0)


async def test_tokens_since_sums_one_users_recent_usage(
    session: AsyncSession,
) -> None:
    """Total input and output tokens for a user inside the window only."""
    owner = await create_owner(session)
    other = await build_user_service(session, RecordingDispatcher()).create(
        name="Grace",
        email="grace@example.com",
        password="password123",
    )
    runs = SqlWorkflowRunRepository(session)
    now = datetime.now(UTC)
    for user_id, created, tokens in (
        (owner, now - timedelta(hours=1), (10, 5)),
        (owner, now - timedelta(hours=2), (3, None)),
        (owner, now - timedelta(days=3), (1000, 1000)),
        (other.id, now - timedelta(hours=1), (50, 50)),
    ):
        run = WorkflowRunRecord(
            id=uuid4(),
            user_id=user_id,
            prompt="hi",
            input_tokens=tokens[0],
            output_tokens=tokens[1],
        )
        run.created_at = created
        await runs.add(run)

    since = now - timedelta(days=1)

    assert await runs.tokens_since(owner, since) == 18
    assert await runs.tokens_since(other.id, since) == 100
    assert await runs.tokens_since(owner + 999, since) == 0
