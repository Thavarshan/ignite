# Codebase audit: 2026-12-28

This is a point-in-time review of the Ignite repository (backend, frontend,
build and quality tooling) following the addition of support tickets, provider-aware
AI model catalogs, single-tenant knowledge base management, and the fullstack
monolith consolidation.

- **Commit audited:** `b62c1942` ("Polish shared workspace surfaces")
- **Method:** automated static checks, full test suites across unit, integration,
  and end-to-end boundaries, and a manual security, architecture, and reliability audit.
- **Status key:** `[ ]` open, `[x]` fixed, `[~]` accepted risk or deferred.

## 1. Summary

Since the initial audit on 2026-12-18 (`4cd89eb`), Ignite has significantly advanced
its product domain toward customer support:
1. **Core Support Domain**: Tickets, ticket conversations, customer-visible messages,
   internal staff notes, and status transition history have been added.
2. **Provider-Agnostic AI Pipeline**: Support for OpenAI, OpenAI-compatible APIs, and
   Anthropic protocol adapters with host allowlists, token quotas, and PII/secret redaction.
3. **Knowledge Base Foundation**: Single-tenant knowledge base metadata, manual/upload/URL
   sources, and versioned snapshots.
4. **Monolithic Fullstack Consolidation**: Consolidated into a single Vite + React SPA
   embedded under `src/ignite/resources`, packaged directly into the Python wheel, and served
   with fallback routing by FastAPI.

The engineering hygiene remains exceptionally high: **1,933 automated tests pass**, strict
static typing is enforced with 0 errors across Pyright, Mypy, and TypeScript, layer
boundaries are strictly preserved by `import-linter`, and branch coverage meets or exceeds
the **95%** threshold across both backend and frontend.

| Severity | Count | IDs |
|---|---|---|
| High | 0 | None |
| Medium | 3 | PERF-01 (fixed), DEV-01 (fixed), EVT-01 (fixed) |
| Low | 3 | SEC-01 (fixed), DOC-01 (fixed), DOC-02 (fixed) |

## 2. What was verified

| Check | Result | Details |
|---|---|---|
| Backend unit tests (`pytest tests/unit`) | **735 passed** | Up from 518 |
| Backend integration tests (`pytest tests/integration`) | **126 passed** | Real PostgreSQL database, up from 91 |
| Combined backend coverage | **95.0%** (gate: 95%) | Evaluated across all 9,463 executable statements and branches |
| Frontend unit tests (`vitest run --project unit`) | **280 passed** | 33 files |
| Frontend integration tests (`vitest run --project integration`) | **792 passed** | 94 files (MSW-mocked API) |
| Frontend coverage | **95.05%** branch, **98.9%** statements | Evaluated with Vitest v8 coverage |
| Static typing | **Clean (0 errors)** | Pyright strict mode, Mypy strict mode (698 files), TypeScript `tsc --noEmit` |
| Linting and formatting | **Clean** | Ruff (Python 3.12), ESLint (JavaScript/TypeScript), Prettier |
| Architecture contracts | **7 kept, 0 broken** | Enforced by `import-linter` (531 files analyzed, 1,732 dependencies) |
| Dependency security audit | **0 vulnerabilities** | `pip-audit` (165 locked Python packages) + `npm audit` (low threshold) |
| License compliance | **Passed** | 85 Python runtime packages, 318 npm production packages |
| Database schema and migrations | **In sync** | `alembic check` reports no new upgrade operations across 29 migrations |

---

## 3. Findings

### PERF-01: Table-wide retention pruning in the workflow reservation request path (Medium)

- [x] Fixed on 2026-12-28. Removed synchronous `prune_older_than` from `WorkflowService.reserve()`. Retention cleanup is now handled out-of-band via `service.prune_expired()`, called both by the `ignite ai:prune` console command (`commands.py`) and automated periodically by the background worker daemon (`QueueWorker._relay_outbox()`). Real prune failures in the worker are logged via `logger.exception("workflow_retention_prune_failed")` rather than swallowed.

**Evidence (code).** In `src/ignite/app/services/workflow.py`, `WorkflowService.reserve()` executes:
```python
prompt = self._safety.prepare_input(prompt)
await self._runs.prune_older_than(self._safety.retention_days)
return await self._runs.add_or_find(...)
```
`WorkflowRunRepository.prune_older_than()` issues a table-wide `DELETE FROM workflow_runs WHERE created_at < cutoff`.

**Impact.** Every time any user posts to `POST /v1/workflows/runs`, a synchronous deletion query runs
inside the request-scoped database transaction. Under production load or burst concurrency, this
introduces unpredictable HTTP request latency, write lock contention on the index and table,
and unnecessary transaction bloat.

**Where.** `src/ignite/app/services/workflow.py:171`, `src/ignite/app/repositories/workflow_run.py:262`.

**Fix.** A dedicated CLI command (`ignite ai:prune`) already exists in `src/ignite/routes/console/commands.py:176`.
Remove `prune_older_than()` from `reserve()` and execute retention pruning via a scheduled worker job or cron task.

**Acceptance criteria.** `reserve()` performs only validation and insertion/lookup; retention deletion runs
out-of-band via worker or scheduler without impacting HTTP latency.

---

### DEV-01: Playwright local execution conflicts with active development servers (Medium)

- [x] Fixed on 2026-12-28. Configured `playwright.config.ts` to use dedicated test ports (API port 18000, Web port 13000, configurable via `E2E_API_PORT`/`E2E_WEB_PORT`), properly exported `E2E_API_URL` to the test runner process and workers, pinned the test database to `process.env.E2E_DB ?? "ignite_e2e"` (preventing any shell `DB_DATABASE` from targeting non-test databases), and corrected `REUSE_SERVER` evaluation (`PLAYWRIGHT_REUSE_SERVER === "true" || "1"`).

**Evidence (code & observed).** `playwright.config.ts` configures:
```ts
const API_URL = "http://127.0.0.1:8000";
const WEB_URL = "http://127.0.0.1:3000";
// ...
webServer: [
  {
    command: "uv run ignite serve --host 127.0.0.1 --port 8000",
    url: `${API_URL}/up`,
    reuseExistingServer: !CI,
  },
  {
    command: "npm run build && npm run start -- --host 127.0.0.1 --port 3000",
    url: `${WEB_URL}/login`,
    reuseExistingServer: !CI,
  }
]
```

**Impact.** When developers follow the standard development workflow (`make serve`) and run `make e2e` or `make test`,
Playwright detects that ports 8000 and 3000 are already in use and skips launching dedicated test servers.
The E2E tests then run against the developer's local `ignite_dev` database rather than the isolated `ignite_e2e` database,
causing authentication and state assertions to fail with spurious 404s.

**Where.** `playwright.config.ts:3-5, 45, 61`.

**Fix.**
1. Default E2E testing ports to dedicated test ports (e.g. API port 18000 and Web port 13000) so development and E2E servers never collide.
2. Set `reuseExistingServer: false` in `playwright.config.ts` unless explicitly opted into via an environment variable.

**Acceptance criteria.** Running `make e2e` while `make serve` is actively running succeeds cleanly without port collision or state pollution.

---

### EVT-01: Support ticket lifecycle changes do not emit domain events (Medium)

- [x] Fixed on 2026-12-29. Added `TicketUpdated`, `TicketAssigned`, and `TicketMessageCreated` domain events. `TicketService` dispatches them only when fields actually change (no-op updates are ignored), `TicketUpdated` carries `status`, `priority`, `team`, and `category`, and `TicketMessageCreated` carries `recipient_id`. Handlers are wired for `NotifyAssignedAgent` (dispatches `SendTicketAssignedEmailJob` and `Notifier` notification), `NotifyReplyAuthor` (dispatches `SendTicketReplyEmailJob` and `Notifier` notification for public messages), `NotifyTicketRequester` (dispatches a status-change email and notification), and `RecordUserActivity`. The frontend `user-activity-timeline.tsx` surfaces all ticket actions with dedicated labels, icons, and contextual details, including unassignment and team/category updates.

**Evidence (code).** In `src/ignite/app/services/ticket.py`:
- `create()` dispatches `TicketCreated`.
- `update()` applies status, team, priority, and assignee changes, but emits no event.
- `add_message()` appends messages and internal notes, updates `ticket.updated_at`, but emits no event.

**Impact.**
- Assigned agents receive no notifications or emails when tickets are routed to them or when customers reply.
- Before the fix, customers received no notifications when agents replied to their tickets or changed ticket status.
- The durable user activity timeline (`RecordUserActivity`) records ticket creation but cannot capture ticket responses or resolutions.

**Where.** `src/ignite/app/services/ticket.py:144, 195`.

**Fix.** Introduce `TicketUpdated`, `TicketAssigned`, and `TicketMessageCreated` events and register listener handlers
for email notification, activity timeline persistence, and event outbox tracking.

**Acceptance criteria.** Updating ticket status, assigning an agent, or adding a message dispatches an event that records
user activity and triggers notification handlers.

---

### SEC-01: `DeferApiResponseMiddleware` buffers all `/v1` responses in memory (Low)

- [x] Fixed on 2026-12-28. Replaced the broad request-level `Accept` bypass with precise response content-type detection (`text/event-stream` or `application/x-ndjson`). True streaming responses emit chunks directly to the client without buffering, while standard JSON mutations remain deferred until commit. Unit tests verify that streaming chunks reach downstream before the inner app completes.

**Evidence (code).** `src/ignite/app/http/middleware/defer_api_response.py` collects all ASGI messages for paths matching `/v1*`
into an array and flushes them only after the underlying ASGI app returns (allowing Dishka to commit the request transaction).

**Impact.** While this guarantees read-after-write consistency for standard REST JSON payloads, any future token-streaming
endpoint (such as server-sent events for AI completions on `/v1/workflows/runs/...`) will have its stream buffered in RAM until
the stream finishes, preventing incremental token delivery to the client.

**Where.** `src/ignite/app/http/middleware/defer_api_response.py:38-57`.

**Fix.** Add a path exemption or header check (e.g. bypass buffering when `scope["path"]` matches an SSE/streaming endpoint or if `Accept: text/event-stream`).

**Acceptance criteria.** Standard JSON mutation endpoints remain buffered until commit; streaming response endpoints bypass buffering.

---

### DOC-01: Orphaned documentation pages omitted from site navigation (Low)

- [x] Fixed on 2026-12-28. Added `api/knowledge.md` to `zensical.toml` under "API reference" and added an "Audits" section indexing both point-in-time codebase audits.

**Evidence (repository).** `docs/api/knowledge.md` and `docs/guide/ai-safety.md` are present on disk with comprehensive content,
but neither is listed in `nav` in `zensical.toml`.

**Impact.** Users browsing the published documentation site at `https://thavarshan.github.io/ignite/` cannot discover or navigate to these pages.

**Where.** `zensical.toml:22-64`.

**Fix.** Add entries for both files to `zensical.toml` under "API reference" and "Usage guide".

**Acceptance criteria.** `uv run zensical build --strict` indexes both pages and displays them in site navigation.

---

### DOC-02: `docs/reference/limitations.md` documentation status statement (Low)

- [x] Fixed on 2026-12-28. Updated `docs/reference/limitations.md` to accurately document the automated GitHub Pages CI/CD workflow (`.github/workflows/docs.yml`).

**Evidence (documentation).** Line 161 of `docs/reference/limitations.md` states:
> *"The site is not yet part of the CI pipeline; run it locally before publishing."*

**Impact.** Commit `add6910` added `.github/workflows/docs.yml` which builds on pull requests and deploys to GitHub Pages on pushes to `main`.
The statement in `limitations.md` is now inaccurate.

**Where.** `docs/reference/limitations.md:161`.

**Fix.** Update the page to reflect that documentation build and deployment are automated via GitHub Actions.

**Acceptance criteria.** `docs/reference/limitations.md` accurately describes the GitHub Pages CI/CD workflow.

---

## 4. Strategic Observations

1. **Single-Tenant Foundation vs. Multi-Tenant Roadmap**:
   - The roadmap and README describe Ignite as a multi-tenant support workspace, but `users`, `tickets`, `channels`, `threads`, `knowledge_bases`, and `roles` contain no `tenant_id` or `workspace_id`.
   - `KnowledgeBase` is explicitly modeled as a singleton (`id = 1`).
   - *Strategic Advice*: If multi-tenancy is planned for the customer support product, introducing tenant scoping before adding ticket custom fields, webhooks, and SLA timers will save substantial migration overhead.

2. **Knowledge Base Ingestion Seam**:
   - The knowledge base domain supports manual text, markdown uploads, and remote URLs. When a URL source is registered, its status is set to `PENDING`.
   - However, no queue worker or ingestion job currently polls or crawls pending URL sources. URL sources remain in `pending` state indefinitely until external content is supplied.

3. **Frontend SPA Integration**:
   - The migration to a Vite + React SPA embedded in FastAPI via `src/ignite/app/http/frontend.py` is executed cleanly:
     - Directory path traversal is strictly blocked (`\x00` checks, `..` checks, `is_relative_to(root)` validation).
     - Production assets use content hashing.
     - Code-splitting is well structured (the primary chunk is ~278 kB minified / ~86 kB gzip).
     - Browser security headers (CSP, HSTS, X-Frame-Options, Permissions-Policy) are shared between the Vite dev server and the FastAPI backend.

---

## 5. Security & Reliability Highlights

Keep these implementations as the benchmark for future development:

- **Atomic Request Transactions & Outbox**:
  FastAPI request sessions are bounded by a single database transaction. If an unhandled error occurs, `_abandon` rolls back the session and clears all staged events. Domain events are staged to `outbox_events` within the same transaction and delivered only after a successful commit.
- **SSRF & Outbound AI Protection**:
  Outbound AI connections require HTTPS, port 443, and a strict host allowlist (`AI_ALLOWED_HOSTS`). Query parameters, credentials in URLs, and URL fragments are rejected. API keys are marked `repr=False` on dataclasses to prevent accidental logging.
- **Password Hashing & Reset Security**:
  Passwords enforce a strict 72-byte UTF-8 cap before reaching bcrypt, eliminating 500 errors. Reset tokens use 256-bit cryptographically secure random values (`secrets.token_urlsafe(32)`). Only the SHA-256 hash of the token is stored in the database. Password reset completion takes an advisory/row lock (`for_update=True`), invalidates active JWTs by incrementing `token_version`, and purges cached auth sessions.
- **Queue Resilience**:
  Atomic worker reservation uses `SELECT ... FOR UPDATE SKIP LOCKED`. Stale leases are automatically reclaimed based on `retry_after`. The background queue worker periodically invokes async Python garbage collection (`collect_garbage_async()`) to prevent long-running worker memory leaks.

---

## 6. How to reproduce verification

```bash
# Code quality and security gates
make lint types architecture audit security
uv run interrogate src

# Test suites
uv run pytest tests/unit -q --no-cov
uv run pytest tests/integration -q --no-cov
npm run test
npm run coverage

# Combined backend coverage (requires both suites)
make unit-test COVERAGE=collect
make integration-test COVERAGE=collect
uv run coverage report --fail-under=95
```
