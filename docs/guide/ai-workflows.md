# AI workflows

AI workflows combine a model catalog, LangChain chat models, a LangGraph
graph, a durable queue job, and persisted run records.

## Model catalog

`models.yaml` defines the default model and the identifiers workflows may
use:

```yaml
default: gpt-4o-mini
defaults:
  chat: gpt-4o-mini
  embeddings: text-embedding-3-small
catalog:
  - id: gpt-4o-mini
    name: GPT-4o mini
    provider: openai
    capabilities: [chat, structured_output, streaming, tool_calling, vision]
    context_window: 128000
  - id: gpt-4o
    name: GPT-4o
    provider: openai
    capabilities: [chat, structured_output, streaming, tool_calling, vision]
    context_window: 128000
  - id: text-embedding-3-small
    provider: openai
    capabilities: [embeddings]
```

`ModelCatalog` exposes:

```python
catalog.default  # "gpt-4o-mini" or None
catalog.all()  # list[ModelDefinition]
```

`ModelDefinition` is a frozen dataclass with provider, capability, context
window, and non-secret model-parameter metadata in addition to `id` and
`name`. `name` defaults to the id, `provider` to `"unknown"`, and
`capabilities` to `["chat"]` when omitted. Capability-specific defaults are
available through `catalog.default_for(ModelCapability)`.

The catalog drives `GET /v1/models`, capability validation, and provider
selection. The `openai` and `openai-compatible` registrations use the
OpenAI API protocol, but maintain separate connection configuration. Other
providers must be explicitly registered; unknown provider labels never fall
back to OpenAI.

## Provider configuration

```yaml
openai:
  api_key: "${OPENAI_API_KEY:-}"
  base_url: "${OPENAI_BASE_URL:-https://api.openai.com/v1}"
  temperature: "${AI_TEMPERATURE:-0}"
  max_tokens: "${AI_MAX_OUTPUT_TOKENS:-2048}"
  timeout_seconds: 30
  max_retries: 1
openai_compatible:
  api_key: "${OPENAI_COMPATIBLE_API_KEY:-}"
  base_url: "${OPENAI_COMPATIBLE_BASE_URL:-https://api.openai.com/v1}"
  allowed_hosts: "${OPENAI_COMPATIBLE_ALLOWED_HOSTS:-}"
  timeout_seconds: 30
  max_retries: 1
```

| Variable | Meaning |
| --- | --- |
| `OPENAI_API_KEY` | Credential used by the OpenAI adapter |
| `OPENAI_BASE_URL` | HTTPS endpoint whose exact host must be in `AI_ALLOWED_HOSTS` |
| `AI_ALLOWED_HOSTS` | Comma-separated exact OpenAI hosts; defaults to `api.openai.com` |
| `AI_TEMPERATURE` | Sampling temperature (float) |
| `AI_MAX_OUTPUT_TOKENS` | Provider-side completion token limit |
| `OPENAI_COMPATIBLE_API_KEY` | Credential for the compatible endpoint |
| `OPENAI_COMPATIBLE_BASE_URL` | HTTPS compatible-provider endpoint |
| `OPENAI_COMPATIBLE_ALLOWED_HOSTS` | Required comma-separated exact endpoint hosts |

## Chat model factory

`LangChainChatModelFactory.create(model=None, *, owner)`:

1. Uses `model` or the catalog default.
2. Rejects a missing or unknown identifier with `InvalidModelError`
   (`422`, code `invalid_model`).
3. Finds the adapter named by the catalog entry, validates provider endpoint
   policy, then builds the application-facing chat model.
4. Wraps it in `CachedChatModel` when a cache is available. The cache
   namespace includes the owner and a fingerprint of provider, model,
   endpoint, and effective sampling/output settings, so one user's
   completions are never served to another user.

```python
from ignite.app.contracts.chat_model_factory import ChatModelFactory

model = factory.create("gpt-4o-mini", owner=user_id)
response = await model.complete("Summarize Ignite.")
```

`ChatModel` exposes `complete(prompt) -> str`; separate contracts expose
typed Pydantic structured output, streaming text, and embeddings without
leaking provider SDK types.
The current safety wrapper buffers a streamed response until it can apply
redaction to the complete output, then yields bounded fragments. This favors
the configured privacy guarantees over low-latency token delivery.
`LangChainChatModel` sends a fixed system policy and a separate user message.
It bounds and redacts provider output. Although model metadata can report
tool-calling support, the application does not bind or execute provider tools.
See
[AI safety and privacy](ai-safety.md) for the trust boundary and residual risks.

### Cached completions

The cached wrapper uses:

```text
chat:<owner>:<settings-fingerprint>:<sha256(prompt)>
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
