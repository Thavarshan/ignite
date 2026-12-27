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
| `OPENAI_BASE_URL` | HTTPS OpenAI-compatible endpoint whose exact host must be in `AI_ALLOWED_HOSTS` |
| `AI_ALLOWED_HOSTS` | Comma-separated exact outbound provider hosts; defaults to `api.openai.com` |
| `AI_TEMPERATURE` | Sampling temperature (float) |
| `AI_MAX_OUTPUT_TOKENS` | Provider-side completion token limit |

## Chat model factory

`LangChainChatModelFactory.create(model=None, *, owner)`:

1. Uses `model` or the catalog default.
2. Rejects a missing or unknown identifier with `InvalidModelError`
   (`422`, code `invalid_model`).
3. Requires HTTPS and an exact host match against `ai.openai.allowed_hosts`,
   then builds `LangChainChatModel` around `ChatOpenAI`.
4. Wraps it in `CachedChatModel` when a cache is available. The cache
    namespace includes the owner, model, and temperature, so one user's
    completions are never served to another user.

```python
from ignite.app.contracts.chat_model_factory import ChatModelFactory

model = factory.create("gpt-4o-mini", owner=user_id)
response = await model.complete("Summarize Ignite.")
```

`ChatModel` is a protocol with one method, `complete(prompt) -> str`.
`LangChainChatModel` sends a fixed system policy and a separate user message.
It accepts bounded plain-string content only and does not bind tools. See
[AI safety and privacy](ai-safety.md) for the trust boundary and residual risks.

### Cached completions

The cached wrapper uses:

```text
chat:<owner>:<model_id>:<temperature>:<sha256(prompt)>
```

Cache hits return the stored string without calling the provider. Reads and
writes fail open. Cached values use the configured AI cache TTL.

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

`POST /v1/workflows/runs` requires `workflows:create`. `RunWorkflowAction`
validates the model against the catalog before it records anything, so an
unknown model is rejected with `422` instead of failing in the worker. The
resolved model (the default when none was requested) is stored on the run:

```python
run_id = await action.execute(
    prompt=request.prompt,
    model=request.model,
    user_id=current.id,
    idempotency_key=idempotency_key,
)
```

`RunWorkflowJob` stores only the run ID and expected user ID on the `ai` queue;
the worker loads the canonical prompt and model from the owned run record. It
has two attempts, a 10/60 second backoff, and a 120-second timeout.

`WorkflowService.run`:

1. Loads the run record or raises `WorkflowRunNotFoundError`, and rejects a
   queued owner ID that does not match the record owner.
2. Returns the stored response when the run already completed, so a retried
   job never calls the model (and bills) twice.
3. Sets `status = "running"`, clears `error`, and saves. If the record is
   already `running`, a previous worker died mid-run: the run is marked
   `failed` with an `Interrupted` error and the model is not called, so a
   crash cannot bill twice. Submit the prompt again to retry.
4. Builds the graph and invokes it with the prompt saved on the run record.
5. On success sets `response`, `status = "completed"`, and saves.
6. On any failure, including a cancellation from the job timeout, sets
   `status = "failed"` and stores a generic safe error before re-raising.

## Safety limits and retention

`ai.safety` configures input/output character limits, default-on PII and secret
redaction, and workflow-record retention. See the
[configuration reference](../reference/configuration.md#aiyaml) for settings.
Expired workflow records are pruned during reservation; schedule
`ignite ai:prune` daily to ensure expiry also runs during idle periods. User
deletion cascades to workflow records. Cached completions expire by
`cache.ai_ttl`; embeddings, memory, checkpoints, retrieval and tools are not
currently used or persisted.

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

`model` is the catalog identifier resolved at queue time, including the
configured default when the request omits it.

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

The request model validates that `prompt` is text and that `model`, when
present, is at most 255 characters. `AiSafety` applies the configured prompt
length limit and redaction before persistence. The action resolves the model
against the catalog before creating a run; an unknown model is rejected
synchronously with `422`, and no job is queued.

## Calls outside the queue

You can use the graph directly for scripts, tests, or another delivery
layer:

```python
from ignite.app.ai.factory import LangChainChatModelFactory
from ignite.app.ai.graph import build_workflow_graph

model = factory.create("gpt-4o-mini", owner=user_id)
graph = build_workflow_graph(model)
result = await graph.ainvoke({"prompt": "Hello", "response": ""})
print(result["response"])
```

If you need persistence and retries, queue a `RunWorkflowJob` instead.
