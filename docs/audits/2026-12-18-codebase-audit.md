# Codebase audit: 2026-12-18

This is a point-in-time review of the Ignite repository (backend, frontend,
build and quality tooling). It is meant to be tracked: every finding has a
stable ID, a status box, and acceptance criteria. Tick the box and add the
commit or PR when a finding is resolved.

- **Commit audited:** `4cd89eb` ("Stop Dependabot version-update PRs")
- **Method:** automated checks, hands-on probes against a real Postgres test
  database, and a manual read of the security-critical code.
- **Status key:** `[ ]` open, `[x]` fixed, `[~]` accepted risk or deferred
  (add a reason).

## 1. Summary

The engineering foundation is unusually strong for an alpha: strict static
analysis, layering enforced by import-linter, thorough authorization checks,
and a well-built Postgres-backed queue. The main risks are a reproducible
500 on long passwords, an open self-registration policy that does not fit the
product direction, and thin abuse controls (rate limiting and LLM cost). The
largest strategic risk is that the repository has far more framework than
product; see [section 6](#6-strategic-observations).

| Severity | Count | IDs |
|---|---|---|
| High | 1 | SEC-02 (fixed) |
| Medium | 6 | BUG-01, SEC-03, SEC-04, SEC-05, SEC-06, DES-05 (all fixed) |
| Low | 7 | SEC-07, SEC-08, SEC-09, DES-01, DES-02, DES-03, DES-04 (all resolved) |

## 2. What was verified

| Check | Result |
|---|---|
| Backend unit tests (`pytest tests/unit`) | 518 passed, 95.4% coverage (gate: 95%) |
| Backend integration tests (`pytest tests/integration`, real Postgres) | 91 passed |
| Frontend tests (`vitest run`) | 881 passed in 107 files |
| `make lint`, `make types`, `make architecture` | Clean (ruff, ESLint, pyright, tsc, import-linter: 7 contracts kept) |
| `make audit` (`pip-audit` + `npm audit`) | No known vulnerabilities |
| Frontend production license check | Passed (335 packages) |

### Not verified

Be aware of these gaps when reading the findings:

- The Playwright e2e suite was not run.
- Behaviour behind a real reverse proxy (`X-Forwarded-For`) was read from code,
  not tested.
- The rate limiter race (SEC-04) was read from code, not reproduced under
  concurrent load.
- Roughly 370 backend files and the frontend components were not read line by
  line. Findings come from the security-critical paths listed in
  [section 8](#8-files-reviewed-in-detail).

## 3. Findings

### BUG-01: Passwords over 72 bytes cause HTTP 500 (Medium)

- [x] Fixed on 2026-12-18 (not yet committed). Request validation now rejects
  passwords over 72 UTF-8 bytes with a 422 on register, login, password setup
  and user update (`app/rules/password.py`). `verify_password` returns `False`
  instead of raising. The frontend validator and API docs match. Regression
  tests cover each request model, the hasher, and register and login end to
  end; 9 of them fail without the fix.

**Evidence (reproduced end to end).** bcrypt 5 raises
`ValueError: password cannot be longer than 72 bytes`. Through the HTTP stack:

- `POST /v1/register` returned 500 for a 100-character ASCII password and for
  30 emoji.
- `POST /v1/login` returned 500 for the same passwords, for an existing account
  and for an unknown one.

The request schemas allow 255 characters (`max_length=255`), and Pydantic
counts characters, not bytes. Multi-byte characters reach the limit at roughly
18 to 24 characters.

**Impact.** Any anonymous caller can trigger a server error and an error-level
log entry. It also makes legitimate users with long passphrases or non-Latin
passwords unable to register or sign in.

**Where.**
`backend/src/ignite/app/support/hashing.py`,
`backend/src/ignite/app/http/requests/{login_user,store_user,complete_password_setup}.py`.
The unknown-user dummy verify in `services/user.py` shares the same failure.

**Fix options.**

1. Validate the byte length (UTF-8) at the request layer and return a 422.
2. Pre-hash with SHA-256 plus base64 before bcrypt, which removes the limit.
3. Move to argon2.

**Acceptance criteria.**

- Register, login and password setup return a 4xx (or succeed) for 100-byte and
  multi-byte passwords, never 500.
- Regression tests cover ASCII and multi-byte input on all three endpoints.
- If hashing changes, existing bcrypt hashes still verify (or are migrated on
  login).

### SEC-02: Public self-registration is open (High, product decision)

- [x] Fixed on 2026-12-18. `AUTH_REGISTRATION` (`open`/`closed`); unset means open only for `APP_ENV=local`, so production is closed by default. Anonymous sign-up when closed returns `403 registration_closed`; administrators can still create users.

**Evidence.** `POST /v1/register` is available to anyone and protected only by
the per-IP throttle. Role escalation is correctly blocked (a non-`user` role
requires an authenticated admin), so this is about who may create accounts, not
privilege escalation.

**Impact.** For a multi-tenant support product, anonymous account creation
gives attackers unlimited accounts. Combined with SEC-03 and SEC-04 it also
defeats per-user limits, and it exposes the LLM endpoint (SEC-05).

**Where.** `routes/api/v1/routes.py`,
`app/http/controllers/auth.py` (`register`).

**Fix options.** Make registration configurable (`AUTH_REGISTRATION=open|invite|closed`),
default to invite-only outside local, and require email verification when open.

**Acceptance criteria.** A documented setting controls registration. The secure
default is covered by a test, and the docs and `.env.example` describe it.

### SEC-03: Throttling is weak and incomplete (Medium)

- [x] Fixed on 2026-12-18.
  - **Per-account login limit:** 10 failed attempts per 15 minutes, keyed on a
    hash of the normalised email, applied to unknown emails too, and cleared
    by a successful login.
  - **Trusted proxies:** `X-Forwarded-For` is read from the right by
    `HTTP_TRUSTED_PROXIES` (default 1), so a forged leading entry no longer
    picks the client address.
  - **Route templates:** keys use the route template instead of the concrete
    URL, so changing an ID neither dodges a limit nor creates counters.
  - **New limits:** the 18 previously unthrottled write routes now have a
    per-user write limit, and the two routes that send invitation emails have
    a stricter per-user limit. Logout stays unthrottled.
  - **Accepted trade-off:** an attacker who knows an email can lock that
    account out for the window by failing on purpose (documented in
    `docs/guide/middleware.md`).
  - **Behaviour change:** creating threads or replies in different channels
    now shares one per-client counter per route template instead of one per
    URL.

**Evidence (code).**

- Keys are `ip:method:path` only. There is no per-account lockout or per-account
  limit on login. Distributed or shared-NAT attackers are not constrained
  per target account.
- With `HTTP_TRUST_PROXY=true` the limiter uses the first `X-Forwarded-For`
  entry. A client can set it unless the proxy overwrites the header. The
  correct entry is the one N trusted hops from the right.
- Routes without `throttle`: user create, update and delete, invitation
  resend, role and permission update and delete, role and permission sync, and
  logout. Invitation resend sends email.

**Verified working.** Failed logins do count. After 5 bad attempts the sixth
returns 429. Failed logins return a handled 422, which does not discard the
counter.

**Where.** `app/http/middleware/throttle.py`, `routes/api/v1/routes.py`,
`config/http.yaml` (`max_attempts: 5`, `window_seconds: 60`).

**Acceptance criteria.**

- Login is limited per account (normalized email) as well as per IP.
- Forwarded-for parsing honours a configured number of trusted proxies, with
  tests for spoofed headers.
- Email-sending and admin-mutation routes are throttled.

### SEC-04: Rate limiter has a read-modify-write race (Medium)

- [x] Fixed on 2026-12-18. `hit()` is now one atomic Postgres upsert
  (`INSERT ... ON CONFLICT DO UPDATE ... RETURNING`), and the rollback of the
  shared session is gone. When reproduced before the fix, 38 to 39 of 40
  concurrent requests passed a limit of 5, so parallel requests largely
  bypassed throttling, including on login. A concurrency test now asserts
  exactly 5 succeed. Counters from finished windows are pruned occasionally,
  because keys come from clients and would otherwise accumulate.

**Evidence (code).** `SqlRateLimitRepository.hit()` reads the row
(`find_by_key`, no `FOR UPDATE`), then increments and saves. Concurrent
requests can read the same count and each write `count + 1`, so a burst can
exceed the limit. On the insert-race path it calls `session.rollback()` on the
request-scoped session, discarding any other pending work in that request.

**Where.** `app/repositories/rate_limit.py`.

**Fix.** Use an atomic upsert (`INSERT ... ON CONFLICT DO UPDATE ... RETURNING`)
or `SELECT ... FOR UPDATE`, and avoid rolling back the shared session. Consider
Redis for the limiter (a Redis client is already a dependency).

**Acceptance criteria.** A concurrency test fires more than the limit in
parallel and at most `max_attempts` succeed.

### SEC-05: No per-user budget on the LLM endpoint (Medium)

- [x] Fixed on 2026-12-18.
  - **Allowance:** `RunWorkflowAction` enforces a per-user allowance for a
    rolling window before it records or queues a run: 100 runs and 200,000
    tokens per 24 hours by default (`AI_QUOTA_MAX_RUNS`,
    `AI_QUOTA_MAX_TOKENS`, `0` for unlimited). Over either limit the API
    returns `429 quota_exceeded` with `Retry-After`. Runs are counted by the
    now-atomic rate limiter.
  - **Idempotent replays:** a repeated `Idempotency-Key` returns the original
    run and does not count.
  - **Usage recording:** token usage is captured through LangChain's usage
    callback and stored on the run (`input_tokens`, `output_tokens`, migration
    0021, exposed in the API). The token allowance is the sum over the window.
  - **Known limits:** the token total comes from finished runs, so a user can
    overshoot by the tokens of runs still in flight, and the run limit is a
    fixed window rather than a sliding one. Per-model cost weighting is not
    implemented.

**Evidence (code).** `POST /v1/workflows/runs` is throttled per IP only. There
is no per-user or per-day quota, no token or cost accounting, and no prompt
size limit beyond 4,000 characters. The model is correctly restricted to the
catalog and an `Idempotency-Key` is supported.

**Impact.** One account, or many accounts (see SEC-02), can drive LLM spend at
the IP rate limit continuously. Jobs are at-least-once (see DES-03), so a
reclaimed job can also trigger a second paid call.

**Where.** `app/http/controllers/workflow.py`, `app/actions/run_workflow.py`,
`app/jobs/run_workflow.py`.

**Acceptance criteria.** A configurable per-user quota (requests and/or tokens
per day) returns 429 when exceeded. Usage is recorded on the workflow run.

### SEC-06: Console logs include local variables by default (Medium)

- [x] Fixed on 2026-12-18. Both console renderers now use a plain traceback
  formatter, so frame locals are never logged in console, file or JSON output.
  Regression tests log an exception raised from a frame holding a credential
  and assert it never appears (the non-JSON case failed before the fix).

**Evidence (observed).** `LOG_JSON` defaults to `false`. The console handler
then uses structlog's dev `ConsoleRenderer`, which printed rich tracebacks with
frame locals when I triggered the 500s from BUG-01. A container started with
defaults will emit locals from any unhandled exception to stdout, and
authentication frames can hold credentials or tokens. JSON mode uses
`format_exc_info`, which has no locals.

**Not confirmed.** The log file handler uses `ConsoleRenderer(colors=False)`,
which I expect omits locals, but I did not verify its output.

**Where.** `app/providers/logging.py`, `config/logging.yaml`.

**Fix.** Default `LOG_JSON=true` outside `APP_ENV=local`, or pass an
`exception_formatter` that never shows locals. Add a test.

**Acceptance criteria.** A forced exception in a request that carries a
password leaves no password or token in console or file output.

### SEC-07: JWT in `localStorage`, no CSP or security headers (Low to Medium)

- [x] Fixed on 2026-12-18. CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` and HSTS are set in `next.config.ts` (unit and e2e tested). Token storage stays in `localStorage` by decision, documented in `docs/guide/frontend.md`; a cookie migration is deferred.

**Evidence.** `frontend/src/lib/token-storage.ts` stores the token in
`localStorage`, so any XSS can exfiltrate it. No `dangerouslySetInnerHTML` was
found, and the ESLint security config helps, but there are no CSP,
`X-Content-Type-Options`, `Referrer-Policy` or frame headers in
`frontend/next.config.ts`. Tokens have no `jti`, so revocation is only "all
sessions for this user" via `token_version`.

**Fix.** Move to an `httpOnly`, `SameSite` cookie (with CSRF handling), or add a
strict CSP and security headers as a minimum. Consider per-session `jti`.

**Acceptance criteria.** Security headers are set and tested. The token-storage
decision is documented.

### SEC-08: `/metrics` is unauthenticated and enabled by default (Low)

- [x] Fixed on 2026-12-18. `METRICS_ENABLED` defaults to `false`; documented in `docs/guide/deployment.md`.

**Evidence.** `METRICS_ENABLED=true` in `.env.example`. The controller
documents "restrict it at the reverse proxy", but nothing in the app enforces
that.

**Fix.** Default to off, or require a bearer token or a separate bind address.

**Acceptance criteria.** The secure default is documented in
`docs/guide/deployment.md`.

### SEC-09: Any authenticated user can list roles and permissions (Low)

- [x] Closed as intended on 2026-12-18. The routes are permission-gated and the seeded `user` role holds the read grants; recorded in `docs/guide/authorization.md` with the way to revoke them.

**Evidence (probed).** A plain `user` receives 200 from `GET /v1/roles` and
`GET /v1/permissions`. The data is read-only, but it reveals the authorization
model.

**Acceptance criteria.** Either restrict to users with the relevant
permission, or record in `docs/guide/authorization.md` that this is intended.

### DES-01: Failed login returns 422, not 401 (Low)

- [x] Closed as intended on 2026-12-18. The 422 is kept and its rationale is in `docs/api/errors.md`.

**Evidence (probed).** Wrong credentials return HTTP 422 with code
`invalid_credentials`. This follows Laravel convention, but clients, proxies and
monitoring commonly treat 401 as the signal for failed authentication.

**Acceptance criteria.** Either switch to 401 with the same body, or document
the choice in `docs/api/auth.md` and `docs/api/errors.md`.

### DES-02: Thread auto-assignment is racy (Low)

- [x] Fixed on 2026-12-18. A per-channel `pg_advisory_xact_lock` is taken before counting; a concurrency test covers it.

**Evidence (code).** `least_loaded_agent` counts assignments and then assigns
without a lock, so concurrent thread creation can pile onto the same agent.

**Where.** `app/support/support_threads.py`, `app/services/thread.py`,
`repositories/thread.py` (`assignment_counts`).

**Acceptance criteria.** Assignment is serialized (advisory lock or
`FOR UPDATE`), with a concurrency test.

### DES-03: Jobs are at-least-once, with no per-run guard (Low)

- [x] Fixed on 2026-12-18. The queue refuses to start when `queue.retry_after` is not longer than the longest job timeout.

**Evidence (code).** A reservation is reclaimed after `queue.retry_after`
(300s in config). `RunWorkflowJob` has a 120s timeout, so the configured values
are consistent. However, `DatabaseQueue.retry_after` defaults to 90s, which is
shorter than the 120s job timeout if anyone constructs the queue directly. A
reclaimed or retried job re-runs the model call.

**Fix.** Validate `retry_after > max(job timeout)` at startup, and make
`RunWorkflowJob` skip runs that are already complete.

### DES-04: No transactional outbox for events and jobs (Low)

- [x] Fixed for domain events on 2026-12-18 (`outbox_events`, migration 0022, relay in the queue worker and `ignite outbox:relay`, at-least-once). Job dispatch is not covered; the queued-run gap in `docs/reference/limitations.md` remains.

**Evidence (code).** `providers/database.py` commits the request session, then
flushes deferred events, then commits again. Events (and the jobs listeners
enqueue) are dispatched only after the first commit. A crash between the two
loses welcome, role-change and invitation emails with no retry.

**Fix.** Write events or jobs in the same transaction as the change (outbox
table), then deliver from the worker. This is a design improvement, not an
urgent bug.

### DES-05: A failed request still commits its database writes (Medium)

- [x] Fixed on 2026-12-18. The session provider rolls back when the container reports an error, and drops the held events. Rate limit counters commit independently on their own pool.

**Evidence (reproduced, found while fixing SEC-03).** A request that fails
after writing still commits. With a simulated failure injected after the user
row was created, `POST /v1/register` returned 500 and the user row persisted.
The session provider has an `except Exception: rollback` branch, but Dishka
finalizes request-scoped generators with `asend(exception)`, which delivers
the exception as the value of `yield` rather than raising it, so the branch
never runs and the session always commits.

**Impact.** Any flow that writes and then raises (a failed role assignment, a
listener error, a domain error after a partial update) leaves partial data
behind. This contradicts the documented intent that events are delivered only
after a successful commit, and it means the throttling counters survive failed
requests only because of this behaviour.

**Where.** `app/providers/database.py` (`session`).

**Fix.** Inspect the value sent into the generator (`outcome = yield session`)
and roll back when it is an exception. Then make rate limit counters commit
on their own, because failed logins must still count and the per-account
login limit relies on it. An integration test now pins that failed logins
count toward the limit, so it will fail if this is changed without that step.

**Acceptance criteria.** A test that fails a request after a write shows the
write is rolled back, and failed logins still count toward both limits.

## 4. Latent risks (no action needed today)

- **Broadcasting is log-only** (`LogBroadcaster`). Events for the private
  `support` threads go to a shared `threads` channel. When a real driver
  (Redis, websockets) is added, channels must be scoped per user or the
  private support threads will leak.

## 5. Things done well

Keep these as the bar for new code.

- **Authorization is enforced in services, not only controllers.** Support-thread
  visibility is applied inside list queries (so pagination cannot leak), and
  replies re-check the parent thread on get, list and create.
- **Login resists user enumeration.** An unknown email still performs a dummy
  bcrypt verification.
- **Token handling.** The JWT algorithm is pinned and `iss` and `exp` are
  checked. The user row and `token_version` are re-read on every request, so
  revocation and deletion apply immediately. Setup tokens are random (256-bit),
  stored hashed, single-use, and expire after 72 hours.
- **Responses do not over-share.** Public profiles omit email, and the user list
  returns only the caller's own record for non-admins.
- **Notifications.** Reply emails go only to the thread's author.
- **Queue.** `FOR UPDATE SKIP LOCKED`, stale-reservation reclaim, retries with
  backoff, timeouts, permanent versus retryable error classes, a `failed_jobs`
  table.
- **Request lifecycle.** One session per request with a single commit, and
  domain events delivered only after the commit. `register` is atomic.
- **Container and CI.** Non-root container user, healthcheck, multi-stage build,
  SHA-pinned GitHub Actions, locked dependency audits.
- **Documentation honesty.** The README separates implemented features from
  planned ones.

## 6. Strategic observations

These are opinions, not defects.

1. **Framework outweighs product.** About 24k lines of backend and about 29k
   lines of frontend TypeScript exist, but the stated goal (AI-powered customer
   support) is mostly absent. The AI code is a single-node LangGraph that sends
   a prompt to a model. There are no tickets, tenants, knowledge base, inbound
   channels or draft-reply approval flow. Recent commits are mostly framework
   work (filesystem and S3 driver, throttling commands, RBAC refinements).
   **Recommendation:** build one vertical slice (inbound message, ticket,
   LLM triage, drafted reply, agent approval, audit record) before adding more
   infrastructure.
2. **Multi-tenancy should come early.** It is far cheaper to add before the
   ticket schema exists than after.
3. **Laravel idioms in Python.** Contracts, concerns, actions, resources and
   `make:`-style commands are familiar to the author but unusual for Python and
   FastAPI contributors. Many contracts have a single implementation.
   Consider removing abstractions that have no second consumer.
4. **Docstring noise.** Many docstrings restate the signature and have broken
   grammar (for example "The registration and authentication requests is
   handled."). They appear to be written to satisfy the docblock linters.
   Prefer fewer, more useful docstrings, and loosen the checks to match.
5. **Wide constructors.** `# noqa: PLR0913` appears on service constructors
   (for example `AuthService`). That suggests some services do too much.

## 7. Suggested order of work

1. BUG-01: fix the 72-byte password crash, with regression tests.
2. SEC-06: stop logging locals by default.
3. SEC-02, SEC-03, SEC-04: registration policy, per-account and proxy-aware
   throttling, atomic limiter.
4. SEC-05: per-user LLM quota and usage recording.
5. SEC-07, SEC-08: security headers and token storage decision, metrics default.
6. SEC-09, DES-01 to DES-04: confirm intent or fix, as capacity allows.
7. Start the product vertical slice (section 6, item 1).

## 8. Files reviewed in detail

Backend (`backend/src/ignite/`):
`app/auth/{jwt,guards}.py`, `app/services/{auth,user,thread,reply}.py`,
`app/support/{hashing,key,support_threads}.py`,
`app/http/middleware/{throttle,cors}.py`,
`app/http/controllers/{auth,workflow,metrics}.py`,
`app/http/requests/*`, `app/repositories/rate_limit.py`,
`app/queue/{database_queue,worker}.py`, `app/providers/{database,logging}.py`,
`app/actions/run_workflow.py`, `app/jobs/run_workflow.py`,
`app/ai/{graph,model_catalog}.py`, `app/listeners/notify_reply_author.py`,
`routes/api/v1/routes.py`, `config/{http,logging,queue}.yaml`.

Paths are as of commit `4cd89eb`. An uncommitted refactor was in progress
when this report was written that moves `app/queue/database_queue.py` to
`app/queue/drivers/database_queue.py`; adjust the paths above if it has landed.

Frontend and tooling: `frontend/src/lib/token-storage.ts`,
`frontend/src/contexts/auth-context.tsx`, `frontend/next.config.ts`,
`backend/Dockerfile`, `Makefile`, `.github/workflows/ci.yml` (first part).

## 9. How to reproduce

```bash
# Gates
make lint types architecture audit
uv --directory backend run pytest tests/unit -q
uv --directory backend run pytest tests/integration -q --cov-fail-under=0
npm --prefix frontend run test
```

BUG-01 can be reproduced with an integration test that posts a 100-byte
password to `/v1/register` or `/v1/login` and asserts a non-5xx status.
Integration tests use a separate `<database>_test` database, so they do not
touch development data.

## 10. Change log

| Date | Change |
|---|---|
| 2026-12-18 | Initial audit at commit `4cd89eb`. |
| 2026-12-18 | BUG-01 fixed. |
| 2026-12-18 | SEC-06 fixed. |
| 2026-12-18 | SEC-04 fixed. |
| 2026-12-18 | SEC-03 fixed. DES-05 added. |
| 2026-12-18 | SEC-05 fixed. |
| 2026-12-18 | SEC-02, SEC-07, SEC-08, SEC-09, DES-01 to DES-05 resolved. Every finding is closed. |
