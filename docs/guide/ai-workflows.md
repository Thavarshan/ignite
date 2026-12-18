# AI workflows

AI workflows combine a model catalog, LangChain chat models, a LangGraph
graph, a durable queue job, and persisted run records.

## Model catalog

`models.yaml` defines the default model and the identifiers workflows may
use:

```yaml
default: gpt-4o-mini
catalog:
  - id: gpt-4o-mini
    name: GPT-4o mini
    provider: openai
  - id: gpt-4o
    name: GPT-4o
    provider: openai
```

`ModelCatalog` exposes:

```python
catalog.default  # "gpt-4o-mini" or None
catalog.all()  # list[ModelDefinition]
```

`ModelDefinition` is a frozen dataclass with `id`, `name`, and
`provider`. `name` defaults to the id and `provider` to `"unknown"` when
omitted.

The catalog drives `GET /v1/models` and the factory's allow-list. The
factory currently always constructs a `ChatOpenAI` client; the `provider`
field is descriptive and does not select an SDK.

## Provider configuration

```yaml
openai:
  api_key: "${OPENAI_API_KEY:-}"
  base_url: "${OPENAI_BASE_URL:-https://api.openai.com/v1}"
  temperature: "${AI_TEMPERATURE:-0}"
```

| Variable | Meaning |
| --- | --- |
| `OPENAI_API_KEY` | API key passed to `ChatOpenAI` |
| `OPENAI_BASE_URL` | OpenAI-compatible endpoint |
| `AI_TEMPERATURE` | Sampling temperature (float) |

## Chat model factory

`LangChainChatModelFactory.create(model=None, *, owner)`:

1. Uses `model` or the catalog default.
2. Rejects a missing or unknown identifier with `InvalidModelError`
   (`422`, code `invalid_model`).
3. Builds `LangChainChatModel` around `ChatOpenAI`.
4. Wraps it in `CachedChatModel` when a cache is available. The cache
   namespace is the owner, model, and temperature, so one user's completions
   are never served to another user.

```python
from ignite.app.contracts.chat_model_factory import ChatModelFactory

model = factory.create("gpt-4o-mini", owner=user_id)
response = await model.complete("Summarize Ignite.")
```

`ChatModel` is a protocol with one method, `complete(prompt) -> str`.
`LangChainChatModel` adapts a LangChain `BaseChatModel` by awaiting
`ainvoke` and returning string content.

### Cached completions

The cached wrapper uses:

```text
chat:<model_id>:<sha256(prompt)>
```

Cache hits return the stored string without calling the provider. Reads and
writes fail open. The key does not include the user, temperature, base URL,
or provider, so identical prompts share a response globally.

## Graph

```python
class WorkflowState(TypedDict):
    prompt: str
    response: str
```

`build_workflow_graph(chat_model)` creates a single-node LangGraph:

```text
START → respond → END
```

The `respond` node calls `chat_model.complete(state["prompt"])` and writes
`state["response"]`.

```python
from ignite.app.ai.graph import build_workflow_graph

graph = build_workflow_graph(model)
result = await graph.ainvoke({"prompt": "Hello", "response": ""})
```

## Checkpointing

The graph is not checkpointed. Earlier versions compiled a checkpointer that
was written but never resumed, so the rows only accumulated. It was removed
along with the `langgraph-checkpoint-postgres` dependency and the
`AI_CHECKPOINT` setting. Add checkpointing together with a multi-turn feature
that reuses a conversation `thread_id`.

## Queued execution

`POST /v1/workflows/runs` calls `RunWorkflowAction` validates the model against the catalog before it records
anything, so an unknown model is rejected with `422` instead of failing in the
worker. The resolved model (the default when none was requested) is stored on
the run:

```python
run_id = uuid4()
await self.runs.add(
    WorkflowRunRecord(
        id=run_id,
        user_id=user_id,
        status=WorkflowRunStatus.QUEUED,
        model=model,
        prompt=prompt,
    ),
)
await self.jobs.dispatch(
    RunWorkflowJob(prompt=prompt, model=model, run_id=run_id, user_id=user_id),
)
return run_id
```

`RunWorkflowJob` runs on the `ai` queue with two attempts, a 10/60 second
backoff, and a 120-second timeout.

`WorkflowService.run`:

1. Loads the run record or raises `WorkflowRunNotFoundError`.
2. Returns the stored response when the run already completed, so a retried
   job never calls the model (and bills) twice.
3. Sets `status = "running"`, clears `error`, and saves. If the record is
   already `running`, a previous worker died mid-run: the run is marked
   `failed` with an `Interrupted` error and the model is not called, so a
   crash cannot bill twice. Submit the prompt again to retry.
4. Builds the graph and invokes it with the prompt.
5. On success sets `response`, `status = "completed"`, and saves.
6. On any failure, including a cancellation from the job timeout, sets
   `status = "failed"`, `error` to `"<ExceptionType>: <message>"`, saves, and
   re-raises so the queue can retry.

The API reads the same record:

```json
{
  "run_id": "…",
  "status": "completed",
  "prompt": "Summarize Ignite in one sentence.",
  "model": null,
  "response": "Ignite is building an AI-powered customer support platform.",
  "error": null
}
```

`model` is the value supplied at queue time. When the request omits it, the
record stays `null` even though the factory used the configured default.

## Usage allowance and token accounting

`RunWorkflowAction` enforces a per-user allowance before it records or queues
a run, so a single account (or many accounts) cannot drive unlimited model
spend through the per-client throttle alone. The allowance is configured under
`ai.quota` in `ai.yaml`:

| Key | Env | Default | Meaning |
| --- | --- | --- | --- |
| `ai.quota.window_seconds` | - | `86400` | Length of the rolling window |
| `ai.quota.max_runs` | `AI_QUOTA_MAX_RUNS` | `100` | Runs per user per window; `0` is unlimited |
| `ai.quota.max_tokens` | `AI_QUOTA_MAX_TOKENS` | `200000` | Input plus output tokens per user per window; `0` is unlimited |

Runs are counted with the same atomic rate limiter used for throttling, so
parallel requests cannot all pass the limit. A repeated idempotency key is
answered without counting. When a limit is reached the action raises
`QuotaExceededError` (`429`, code `quota_exceeded`, with `Retry-After` set to
the window length).

Token usage is recorded on the run. `WorkflowService.run` attaches LangChain's
`UsageMetadataCallbackHandler` to the graph, then stores the summed input and
output tokens in `workflow_runs.input_tokens` and `output_tokens` (also for
failed runs). A run answered from the completion cache never calls the model
and records `0`. The token allowance is the sum of those columns for the user
since the start of the window, so runs from before the columns existed count as
zero.

## Validation timing

The request model validates only that `prompt` is 1–4000 characters and
that `model`, when present, is at most 255 characters. The catalog check
happens in the worker factory. An unknown model therefore receives
`202 Accepted`, then fails during execution and is recorded on the run
(`status = "failed"`, `error = "InvalidModelError: The model [...] is not
available."`), subject to queue retries. See
[Known limitations](../reference/limitations.md).

## Calls outside the queue

You can use the graph directly for scripts, tests, or another delivery
layer:

```python
from ignite.app.ai.factory import LangChainChatModelFactory
from ignite.app.ai.graph import build_workflow_graph

model = factory.create("gpt-4o-mini")
graph = build_workflow_graph(model)
result = await graph.ainvoke({"prompt": "Hello", "response": ""})
print(result["response"])
```

If you need persistence and retries, queue a `RunWorkflowJob` instead.
