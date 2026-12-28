# Known limitations

Ignite is alpha software. This page records behaviour that is easy to
misread, especially where the implementation is less strict than the
happy-path documentation suggests. Treat it as a map of seams, not a
guarantee that every item will remain unchanged.

## Workflow runs and queue

### Run creation and job execution are not exactly once

A completed run returns its stored response without calling the model, and a
later success clears a stale `error`. `Idempotency-Key` makes repeated create
requests for the same user return the original run without queuing another job.
Without a key, a client retry creates another run. Queue execution itself is
not exactly once: an ambiguous provider timeout can be retried and may incur a
second model call.

### The run row and job row can diverge

`RunWorkflowAction` inserts the run and dispatches the job in sequence.
If the process dies between the two operations, a `queued` run can exist
without a job. The event outbox covers domain events only, not job dispatch,
and there is no reconciliation loop or transition audit.

## Events and transactions

### Repository transactions are savepoints in practice

`Repository.transaction()` opens a transaction only when the session has
none. Most request flows have already begun one through a read, so writes
use a `SAVEPOINT` and the outer session provider commits later. The
`transaction()` context manager is not a top-level commit boundary.

### Events are delivered at least once

Events are stored with the request's transaction and delivered after the
commit; a relay delivers any that were not. A listener can therefore run twice
for the same event, and delivery order across requests is not guaranteed once
the relay is involved. See
[Domain events](../guide/events.md#timing-and-transactions).

### Rate limit counters commit separately

Counters use their own connection pool and transaction, so they survive a
rolled-back request. A counter can therefore count a request whose other work
was undone, which is intended for failed logins.

## Authentication and cache

### Chat completions are scoped, not shared

Completions are cached under the owner, model, and temperature. The cache key
does not include the base URL or provider, so changing either endpoint keeps
serving older completions until `cache.ai_ttl` expires. Cached completions are
stored in Redis in plain text, so restrict Redis access for sensitive prompts.

## HTTP behaviour

### 404 before 403 leaks record existence

User, workflow, and forum controllers load the record first, then
authorize. A missing id returns `404`; another user's id returns `403`.
If existence must not leak, authorize without revealing which case
occurred.

### Empty updates still have side effects

Unknown request fields are rejected with `422` through `BaseRequest`, but
an empty `{}` update remains valid. It still persists the user record and
fires `UserUpdated`, queues mail, notifies, broadcasts, and invalidates
the cache.

### Health routes are not exempt from JSON enforcement

`/health` and `/up` are not in `http.json.ignore_paths`. A probe that
sends `Accept: text/html` receives `406` before the handler runs.

### Throttling is opt-in proxy-aware

The key uses the socket address unless `HTTP_TRUST_PROXY=true`, in which case
it uses the `X-Forwarded-For` entry `HTTP_TRUSTED_PROXIES` places from the
right. Enable that only behind a proxy that appends to the header. Throttled responses carry `Retry-After`. On
`POST /v1/workflows/runs` and the forum creation endpoints, `throttle` is
declared before `authenticate`, so unauthenticated attempts count against the
limit.

## Database

### Tests exercise migrations

The suite creates schema from model metadata with `create_all`, then
truncates. Alembic revisions are tested separately, but model/migration
drift is not caught by the integration suite.

### Failed jobs are write-only

`failed_jobs` records the failure but has no retry, forget, or replay
command. The row does not store `max_attempts`/`backoff`, so faithful
requeue requires reconstruction from the job class.

### Migration discovery assumes a source tree

`ignite migrate` searches upward for `alembic.ini`. The wheel does not
package that file, so an installed package needs the file in the working
tree or next to the installation.

## Configuration

### Selectors fail silently

`cache.default` and `mail.default` choose a fallback for unrecognised values.
A typo does not fail startup; it changes behaviour quietly. The same is true
for an unknown `auth.default`, which uses guard defaults.

### Secrets fail late

A missing `APP_KEY` raises when the JWT service is first constructed, not at
startup. An empty OpenAI key fails inside the worker after a run has been
accepted.

## Queue and security

### The job resolver trusts stored paths

`resolve_job` imports `module:qualname` with `importlib` and checks that
the target is a `Job` subclass. Anyone who can write to `jobs` can cause
an import and execute a job with full dependency injection. Protect the
table.

### Queue names are unvalidated

`mail` and `ai` are class attributes on jobs. Nothing checks that a
worker's `--queue` matches a known name; a typo simply polls an empty
queue.

### `--once` can process several jobs

`--once` applies per worker task. With concurrency 4, a one-shot run can
process up to four jobs.

### Mail defaults fail on a fresh install

The default transport is Resend with an empty API key. Queued account
emails fail with `RuntimeError`, are retried, and land in `failed_jobs`.
Set `RESEND_API_KEY` or `MAIL_MAILER=log`.

## Docker and tooling

### Compose Redis URL

`.env.example` sets `REDIS_URL=redis://127.0.0.1:6379/0`. The Compose
service sets `REDIS_URL` to the `redis` service, which takes precedence, so
the container uses that unless you export a different value. Caching fails
open, so a misconfiguration is silent.

## Documentation

This site is built with Zensical from `docs/`. The `make docs-build` target
runs in strict mode, so a broken navigation target fails the build. The
documentation is built on pull requests and deployed to GitHub Pages on
pushes to `main` via `.github/workflows/docs.yml`.
