# Workflow run endpoints

AI workflow runs are queued asynchronously. Creating a run returns `202`
with an identifier; a worker on the `ai` queue performs the model call and
updates the persisted record.

## Workflow run resource

```json
{
  "run_id": "6f0f7ac8-9c4b-4d6a-ae63-3a9c4c4f2e11",
  "status": "completed",
  "prompt": "Summarize Ignite in one sentence.",
  "model": "gpt-4o-mini",
  "response": "Ignite is building an AI-powered customer support platform.",
  "error": null,
  "input_tokens": 21,
  "output_tokens": 12
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `run_id` | string (UUID) | Run identifier |
| `status` | string or null | `queued`, `running`, `completed`, or `failed` |
| `prompt` | string or null | Prompt submitted with the run |
| `model` | string or null | Resolved model identifier, including the default |
| `response` | string or null | Model response after completion |
| `error` | string or null | Failure summary after a failed run |
| `input_tokens` | integer or null | Prompt tokens the model billed; `null` until the run has finished, `0` when the answer came from the cache |
| `output_tokens` | integer or null | Completion tokens the model billed; same rules |

## Create a run

```http
POST /v1/workflows/runs
Authorization: Bearer <token>
Content-Type: application/json
```

Requires authentication, `workflows:create`, and is throttled.

### Request body

| Field | Type | Required | Rules |
| --- | --- | --- | --- |
| `prompt` | string | Yes | Text within the configured `ai.safety.max_input_chars` limit (4000 by default) |
| `model` | string or null | No | Max 255 characters |

When `model` is omitted or `null`, `models.default` is resolved before the run
is recorded. The run stores that resolved model identifier.

### Idempotency

Send an `Idempotency-Key` header (up to 255 characters) to make retries safe.
A repeated key from the same user returns the run created by the first
request, with the same `202` response, and queues no second job. Keys are
scoped to the user, so two users may use the same key.

The first request's body is the one that runs. A later request with the same
key and a different body still returns the first run. Use a new key for a
different request.

### Example

```bash
curl -X POST http://127.0.0.1:8000/v1/workflows/runs \
  -H "Authorization: Bearer $IGNITE_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Summarize Ignite in one sentence.","model":"gpt-4o-mini"}'
```

### Response `202 Accepted`

```json
{
  "run_id": "6f0f7ac8-9c4b-4d6a-ae63-3a9c4c4f2e11",
  "status": null,
  "prompt": null,
  "model": null,
  "response": null,
  "error": null
}
```

Only `run_id` is populated. Persisted fields are available from the show
endpoint.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `403` | `forbidden` | Missing `workflows:create` permission |
| `413` | `ai_content_rejected` | Prompt is blank or exceeds the configured limit |
| `422` | `validation_error` | Prompt is missing or model is too long |
| `422` | `invalid_model` | Model is not in the configured catalog |
| `422` | `invalid_model_provider` | Model provider is not registered |
| `422` | `unsupported_model_capability` | Catalog model or provider lacks chat support |
| `429` | `too_many_requests` | Throttle exceeded |
| `429` | `quota_exceeded` | The user has used their runs or tokens for the current window; `Retry-After` gives the window length in seconds |

Unknown models, providers, and chat capabilities are rejected before the run is
recorded or queued.

### Usage allowance

Each user has an allowance for a rolling window (24 hours by default): a
number of runs (`AI_QUOTA_MAX_RUNS`, default 100) and a number of tokens
(`AI_QUOTA_MAX_TOKENS`, default 200,000, counting input and output). A request
over either limit is refused with `429 quota_exceeded` before anything is
recorded or queued. A limit of `0` switches that limit off. A repeated
`Idempotency-Key` returns the original run without counting against the
allowance. The token total comes from runs that have already finished, so a
user can overshoot by the tokens of the runs still in flight.

### Side effects

- Inserts a `workflow_runs` row with `status = "queued"`.
- Dispatches `RunWorkflowJob` to the `ai` queue with a 120-second timeout,
  two attempts, and a 10/60 second backoff.
- The run and job writes use the request-scoped session. When a request
  transaction is already active (for example after the throttle check's
  read), both are committed together at the end of the request.

## List runs

```http
GET /v1/workflows/runs?limit=20&offset=0
Authorization: Bearer <token>
```

Return one page of the runs the authenticated user started, newest first.
Other users' runs are never included, including for administrators.
Requires `workflows:read`.

### Query parameters

| Parameter | Type | Meaning |
| --- | --- | --- |
| `limit` | integer | Maximum number of runs to return |
| `offset` | integer | Number of runs to skip |

### Response `200 OK`

A collection: `{"data": [WorkflowRunResource, ...]}`.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `403` | `forbidden` | Missing `workflows:read` permission |
| `422` | `validation_error` | Invalid paging parameters |

## Show a run

```http
GET /v1/workflows/runs/{run_id}
Authorization: Bearer <token>
```

Requires `workflows:read`. Users may read their own runs; administrators may
read any run.

### Path parameters

| Parameter | Type | Meaning |
| --- | --- | --- |
| `run_id` | UUID | Run identifier |

### Example

```bash
curl http://127.0.0.1:8000/v1/workflows/runs/$RUN_ID \
  -H "Authorization: Bearer $IGNITE_TOKEN"
```

### Response `200 OK`

A `WorkflowRunResource`, as shown above.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `404` | `workflow_run_not_found` | No run with that id |
| `403` | `forbidden` | Missing permission or the run belongs to another user |
| `422` | `validation_error` | Path is not a valid UUID |

```json
{
  "code": "workflow_run_not_found",
  "message": "Workflow run 6f0f7ac8-9c4b-4d6a-ae63-3a9c4c4f2e11 not found."
}
```

## Status lifecycle

```text
queued ──> running ──> completed
                    └─> failed
```

| Status | Meaning |
| --- | --- |
| `queued` | Row exists and the job is waiting |
| `running` | A worker is executing the graph |
| `completed` | `response` contains the model output |
| `failed` | `error` contains the failure summary |

`status` is `null` only in the creation response, before the run is read
back.

The service sets `running` before invoking the graph. On an exception it sets
`failed`, stores a safe generic error, and re-raises so the queue can retry. A
retry can move a run from `failed` back to `running`. A worker timeout is
recorded as failed before cancellation propagates. If a worker dies without
recording the cancellation, a later attempt marks the stale `running` run as
interrupted rather than calling the model again.

## Default model

If `model` is omitted, `models.default` is resolved when the request is
accepted and stored on the run.

## Working with the queue

```bash
# Process AI jobs only
make queue-work ARGS="--queue ai"

# Process one batch and exit
make queue-work ARGS="--once --queue ai"

# Inspect pending and failed counts
make queue-status
```

See [Queues and jobs](../guide/queues.md) for retry and timeout details.
