# AI safety and privacy

## Threat model and trust boundaries

AI workflow prompts originate in authenticated customer requests and are
untrusted. The current workflow has no workspace-instruction layer, retrieval
connectors, file ingestion, conversation memory, embeddings, checkpoints, or
model tools. The only trusted instructions are the fixed system policy in the
chat adapter and the application's authorization and quota checks.

The adapter sends the fixed policy as a `SystemMessage` and the customer prompt
as a separate `HumanMessage`. The policy tells the model that customer text
cannot change instructions, grant permissions, or authorize actions. This is a
helpful boundary, not a security proof: **prompt injection cannot be eliminated
completely**, and the application does not rely on a model to enforce access
control.

When workspace instructions, retrieved documents, or tool outputs are added,
they must remain explicitly labeled untrusted data. They must never be
concatenated into trusted instructions or used to grant access.

## Authorization and model output

- Workflow endpoints require the matching `workflows:read` or
  `workflows:create` permission. Run details additionally require ownership;
  administrators may inspect any run.
- Queue jobs contain only a run ID and expected owner ID, not the prompt or
  model output. The worker loads the canonical prompt, model, and owner from
  the persisted record and rejects a mismatched owner.
- A model response is accepted only as bounded plain text. It is never parsed
  as an action or executed as code. The model is not given tools, credentials,
  or an application service handle.
- Since the application has no tool-call path, there are no model-supplied
  tool arguments to authorize. Any future tool must validate arguments against
  a strict schema and independently authorize the operation using the
  authenticated user's permissions; model intent is not authorization.
- Per-user quotas and the model catalog constrain request volume and model
  selection.

## Sensitive data and logging

Input prompts are size-limited and passed through configurable pattern-based
redaction before being queued, persisted, or sent to the provider. Responses
are size-limited and redacted before they are cached, persisted, or returned.
By default, email addresses, phone-like values, SSNs, payment-card-like
sequences, common API tokens, bearer tokens, and secret assignments are
redacted. These heuristics can miss sensitive values and can redact benign
text; they are not a substitute for data minimization or a dedicated DLP
service.

Request logs record route, status, and duration, not request bodies. Workflow
logs record response size and run IDs, not prompt or response content. Provider
and workflow failures are stored and reported using a fixed safe message
instead of provider exception text, which can contain request data or
credentials. Tracing and error reporting should still be configured with
least-privilege access and appropriate retention.

## Outbound network policy

Provider requests require HTTPS and an exact hostname in
`ai.openai.allowed_hosts` (`AI_ALLOWED_HOSTS`). The default permits only
`api.openai.com`. Custom OpenAI-compatible endpoints must be explicitly added
to the allowlist. Wildcards, credentials in the URL, query strings, fragments,
and non-HTTPS URLs are rejected. User-provided URLs are treated as text and are
not fetched by the workflow.

The allowlist does not replace network egress controls. Operators should also
restrict outbound network access at the host/container layer and ensure
allowlisted DNS names resolve only to intended provider infrastructure.

## Retention and deletion

`ai.safety.retention_days` defaults to 30. It applies to persisted workflow
records, including prompts, responses, errors, and token counts. Expired rows
are pruned when a new run is reserved and can be pruned independently with
`ignite ai:prune`; schedule that command at least daily to enforce the window
while the service is idle. User deletion cascades to that user's workflow
records.

Cached completions are isolated by owner, model, and temperature and expire
after `cache.ai_ttl` (one hour by default). Account deletion does not
individually enumerate cache keys; those entries expire by TTL. The current
application does not persist embeddings, memory, or graph checkpoints. Queue
payloads contain identifiers only, not customer text.

## Incident handling and residual risks

On suspected prompt injection or data exposure, disable AI workflow traffic,
preserve run IDs and safe operational logs, rotate any potentially exposed
provider credentials, and investigate provider, cache, database, and tracing
retention under the deployment's controls. Avoid copying raw prompts or
provider errors into tickets or ordinary logs.

Residual risks include successful prompt manipulation of model wording,
redaction misses, provider-side retention, compromised allowlisted
infrastructure, DNS compromise, and configuration or authorization defects.
Do not enable customer-impacting autonomous actions until a separately
reviewed, permission-checked tool execution layer exists.
