# Changelog

All notable changes to this project will be documented here.

## [Unreleased]

## [0.3.0] - 2026-12-29

### Added

- Support tickets with assignment, priorities, status history, threaded
  conversations, access controls, and requester and agent email notifications.
- Single-tenant knowledge base management for sources and documents, including
  refresh and enable/disable controls.
- A provider-aware AI model catalog with configurable chat and embedding
  providers, plus support-aware workflow runs and AI safety controls.

### Changed

- Expanded RBAC permissions for tickets and knowledge management, and refreshed
  the related administration, dashboard, workflow, and support interfaces.
- Queue workers can process queued work in the web process.

### Fixed

- Ticket status changes now notify requesters and queue the corresponding
  email.
- `db:seed-demo` now seeds RBAC and the configured administrator before demo
  fixtures, so it works on a freshly migrated database without a separate
  `rbac:seed` step.

## [0.2.0] - 2026-12-23

### Added

- A repeatable, batched local load-test dataset with at least one million users
  and one million threads, plus channels and replies. `make seed-demo` remains
  available for a small demo-only setup.
- `migrate:refresh`, a local-only command that rebuilds the schema through
  Alembic from `base` to `head`.
- Durable user activity histories and a redesigned profile activity timeline.

### Changed

- `make seed` now includes the million-record load-test dataset by default.
- GitHub Actions E2E setup uses the small demo-only seed to keep browser tests
  fast and deterministic.
- Frontend UX pass across admin, account, workflow, profile and auth pages:
  tooltips on icon buttons, relative times with the exact date on hover, copy
  buttons (links, IDs, emails), at-a-glance stat cards, client-side search of
  the admin users and permissions pages, a password strength meter with show/hide
  and a Caps Lock warning, a split-layout auth shell, an account summary, a role
  summary with progress, "Select all" per resource and Discard for unsaved
  changes, workflow example prompts, character counter, Ctrl/Cmd+Enter to run,
  a run progress stepper and status tabs in the history, channel metadata, and a
  keyboard shortcuts dialog opened with `?`. Added the shadcn `tabs` and
  `progress` components.
- Frontend redesign of the forum surfaces, using shadcn/ui components only:
  an indigo accent on a neutral palette (light and dark), a refined header with
  a Ctrl/Cmd+K jump menu for pages and channels, richer channel cards, a thread
  list with client-side search and sorting of the current page, an "Author"
  badge on replies by the thread's author, and a reply composer that posts with
  Ctrl/Cmd+Enter. Added the shadcn `separator`, `tooltip`, `toggle-group`,
  `command`, `hover-card`, `kbd` and `input-group` components (and `cmdk`).
  Avatar initials in the header now use the first and last word of a name, like
  the rest of the app.
- **Breaking:** anonymous registration is closed unless `AUTH_REGISTRATION=open`
  or `APP_ENV=local`. Closed sign-up answers `403 registration_closed`;
  administrators can still create users. Migration: set `AUTH_REGISTRATION=open`
  to keep public sign-up in production.
- `METRICS_ENABLED` defaults to `false`; `/metrics` is not authenticated. Set it
  to `true` where the proxy restricts the path.
- A request that fails is now rolled back, not committed. Failed requests used
  to keep their writes. Rate limit counters commit on their own small pool
  (`DB_RATE_LIMIT_POOL_SIZE`), so failed logins still count.
- Domain events are stored in a transactional outbox (`outbox_events`, migration
  0022) and delivered after the commit; the queue worker and
  `ignite outbox:relay` deliver any that were missed. Delivery is at least once,
  so listeners must tolerate repeats. New `events.outbox.*` settings.
- The queue refuses to start when `queue.retry_after` is not longer than the
  longest job timeout.
- Support thread auto-assignment takes a per-channel advisory lock, so
  concurrent requests no longer pick the same agent.
- The SPA is now a Vite + React application under
  `src/ignite/resources/js` (instead of a Next.js app), served by FastAPI
  from the root `public` directory. Repository
  tooling, docs, CI, and Docker use the consolidated root layout; the
  browser API origin is configured with `VITE_API_URL` (replacing
  `NEXT_PUBLIC_API_URL`), and FastAPI serving is controlled by
  `FRONTEND_ENABLED`, `FRONTEND_PUBLIC_DIR`, and `FRONTEND_API_URL`.
- The frontend sends a Content-Security-Policy, `X-Content-Type-Options`,
  `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and (in
  production) HSTS. `connect-src` allows `VITE_API_URL`; add any other
  origin the app must call to
  `src/ignite/resources/js/lib/security-headers.ts`.
- Documented: failed login stays `422 invalid_credentials`, and roles and
  permissions are listable by any signed-in user by design.

- Repository identity refreshed for the AI customer-support direction:
  the README is now a product landing page that separates implemented
  behaviour from planned work, and the documentation site gained product
  overview and roadmap pages (`docs/product/`). The Python package
  description in `pyproject.toml` matches the new positioning.
  No application code, API contracts, or dependencies changed.
- Community health files improved: richer bug report and feature request
  templates, a pull request template, security reporting guidance in
  `SECURITY.md`, an expanded code of conduct, and a documented label
  taxonomy in `.github/labels.yml` (`type:`, `priority:`, `area:`,
  `status:` prefixes).
- Framework HTTP errors use specific codes for common statuses: `not_found`,
  `forbidden`, `not_acceptable`, `unsupported_media_type`,
  `method_not_allowed`, `too_many_requests`, and `service_unavailable`. Other
  statuses still use `http_error`. Migration: clients that match on
  `http_error` must match the new codes.
- CORS origins default to the local frontend (`http://localhost:3000`,
  `http://127.0.0.1:3000`) instead of `*`. Set `CORS_ALLOW_ORIGINS` to a
  comma-separated list for other origins.
- Configuration keys read by code are required. A missing key raises
  `MissingConfigError` instead of falling back to a literal. Keys such as
  `http.throttle.*`, `cache.user_ttl`, and `queue.*` come from the shipped YAML.
  Migration: custom configuration must define them, or keep the shipped values.
- The user snapshot TTL is `cache.user_ttl` (`CACHE_USER_TTL`, default 60).
- Permission grant changes and permission deletes evict the cached access
  data of every affected user immediately.
- Authorization is injected: controllers receive their policies from the
  container and call `authorize(policy.action(...))`. Ownership policies take
  the owner's identifier.
- The test schema comes from the Alembic migrations, and an integration test
  fails when the migrations and the models differ. `make ci` runs every job in
  `.github/workflows/ci.yml`, including `migration-check`.
- A custom `Config` passed to `Application.configure` reaches the container,
  logging, and the app.
- The logout endpoint goes through `LogoutUserAction`. The workflow run
  response is built from the record by `WorkflowRunResource.from_record`.
- Pagination query parameters reject unknown fields.
- The `email_already_registered` and `invalid_model` errors populate `errors`.

- JWTs are signed with `APP_KEY` only. The `JWT_SECRET` override is removed.
  Migration: remove `JWT_SECRET` from `.env`; existing tokens stop validating
  if `APP_KEY` changed.
- `ignite rbac:seed` requires `ADMIN_PASSWORD` outside `APP_ENV=local`.
- `QUEUE_RETRY_AFTER` defaults to `300` seconds, above every job timeout.
- Workflow runs are validated against the model catalog at request time and
  return `422` for unknown models. The resolved model is stored on the run.
- Completions are cached per owner, model, and temperature.
- List endpoints (channels, threads, replies, roles, permissions) accept
  `limit` and `offset`, with a default and maximum of 100. Migration: clients
  that read more than 100 records must page through the collection.
- Events are delivered after the request's transaction commits, and a failing
  listener is logged without failing the request.
- Profiling is off by default (`PROFILING_ENABLED=false`).
- Throttled responses include `Retry-After`. `HTTP_TRUST_PROXY=true` makes the
  client address come from `X-Forwarded-For`.
- The Docker image runs as a non-root user.
- Update and delete routes load their record with a row lock
  (`for_update=True`) before the policy check, so the check and the write see
  the same row until the request's transaction ends.
- Providers bind their services in `__init__` with `self.provide(...)`
  instead of `@provide` decorators. Behaviour is unchanged.
- Jobs: subclasses still declare their services as typed `handle` parameters.
  The base `handle` signature accepts them, so job authors need no change.
- Pyright and Mypy check `src`, `tests`, and `scripts` in strict mode with no
  suppression comments. Third-party typing gaps are contained in typed
  boundaries (`_pyjwt`, the LangGraph builder, the Redis client).

### Removed

- `OwnedRecord` protocol; ownership policies take the owner's identifier.
- `AuthorizesRequests.authorize(action, ...)`; use `authorize(decision)`.
- Private console helpers are public (`seed_database`, `seed_rbac`,
  `alembic_config`, `work_queue`, `report_queue_status`, `clear_queue`), and
  `config.resolve_values` replaces the private `_resolve`.

- `AI_CHECKPOINT` and the `langgraph-checkpoint-postgres` dependency. The
  graph never resumed a checkpoint. Checkpointing will return with multi-turn
  chat.
- The `DatabaseQueue.discard` method and the unused `ignite.app.support`
  helpers (`helpers`, `concurrency`, `parallel`).

### Security

- The password hash is no longer cached. The cache holds only role and
  permission data, and token revocation is checked against the database.
- The last administrator cannot lose the admin role or be deleted.
- Built-in roles (`admin`, `agent`, `user`) cannot be deleted or renamed.
- Unknown-email logins perform the same hash check as known emails.
- Recipient addresses are no longer written to the mail log.
- Exception logs never include local variables, which could hold passwords
  and tokens. The console renderer used to print them by default.
- Rate limit counters are updated atomically. Parallel requests could all read
  the same count and exceed the limit; 38 of 40 concurrent requests passed a
  limit of 5.
- Throttling keys on the route template, not the concrete URL, so changing an
  identifier cannot avoid a limit or create new counters. Counters from
  finished windows are pruned.
- `X-Forwarded-For` is read from the right, counting `HTTP_TRUSTED_PROXIES`
  (default `1`) entries, so a client cannot choose its own address by sending
  the header. Migration: set `HTTP_TRUSTED_PROXIES` to the number of proxies
  in front of the app when `HTTP_TRUST_PROXY=true`.
- Failed logins are limited per account (10 per 15 minutes by default) as well
  as per client address.
- Authenticated changes to users, roles, permissions, channels, threads, and
  replies are limited per user, and invitation emails per user.
- AI workflow runs have a per-user allowance (100 runs and 200,000 tokens per
  24 hours by default, `AI_QUOTA_MAX_RUNS` and `AI_QUOTA_MAX_TOKENS`, `0` for
  unlimited). A user over either limit gets `429 quota_exceeded`. A repeated
  idempotency key does not count.

### Fixed

- `workflow_runs.user_id` has a foreign key with cascading deletes.
- A run cancelled by a job timeout is recorded as `failed`, and a completed
  run is never billed again.
- A database error while reserving a job no longer stops every worker slot.
- Permanent job errors are not retried.
- `Config.get_bool` parses strings such as `"false"` correctly.
- Workflow runs record the tokens the model billed (`input_tokens` and
  `output_tokens` on the run and in the API). Migration `0021` adds the columns.
- Register, login, password setup, and user updates return `422` for a
  password over 72 bytes instead of failing with a `500`. bcrypt cannot hash
  more, and the limit counts bytes, so multi-byte characters reach it sooner.
- Bandit accepts the documented local-only demo password without weakening the
  security scan.
- Profile activity history now has matching loading, empty, error, pagination,
  and dark-mode avatar states.

### Breaking

- `make seed` now creates a large local dataset and requires substantial time
  and database storage. Use `make seed-demo` for the previous lightweight
  sample-data workflow.

## [0.1.0] - Initial release

- Initial project scaffold.
