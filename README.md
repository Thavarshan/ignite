# Ignite

[![CI](https://github.com/Thavarshan/ignite/actions/workflows/ci.yml/badge.svg)](https://github.com/Thavarshan/ignite/actions/workflows/ci.yml)

An experimental high-throughput AI workflow engine.

## Requirements

- Python 3.12, 3.13, or 3.14
- [uv](https://docs.astral.sh/uv/)
- Node.js 20.9 or newer and npm (for the frontend)

## Installation

```bash
git clone <repository-url>
cd ignite
make install
```

## Usage

Start the HTTP server:

```bash
make serve
```

The application is then available at `http://127.0.0.1:8000`, with:

- `GET /health` and `GET /up` — database readiness checks
- `POST /v1/register` — register and receive a JWT
- `POST /v1/login` — authenticate and receive a JWT
- `GET /v1/me` — current user (requires a token)
- `POST /v1/logout` — end the request (requires a token)
- `GET /v1/models` — available AI models (requires a token)
- `POST /v1/workflows/runs` — queue an AI workflow run (requires a token, throttled)
- `GET /v1/workflows/runs/{run_id}` — inspect a run's status and response (owner only)
- `/v1/users` and `/v1/users/{username}` — the current user's record: list (self only), show, update and delete (requires a token; users are addressed by their generated username, never by numeric ID; other users' records return `403`)
- `/v1/channels` and `/v1/channels/{channel_slug}` — forum channels: list and show (requires a token); create, update and delete are administrator-only; slugs are generated automatically and kept unique (the reserved `support` slug is locked)
- `/v1/channels/{channel_slug}/threads` and `/v1/threads/{thread_slug}` — discussion threads: list within a channel, show, create, update and delete (requires a token; only the author may update or delete; slugs are generated automatically and kept unique; threads in the `support` channel are load-balanced to an agent and visible only to the author, the assigned agent, and administrators)
- `/v1/threads/{thread_slug}/replies` and `/v1/replies/{reply_id}` — thread replies: list within a thread, show, create, update and delete (requires a token; only the author may update or delete)
- `/v1/roles` and `/v1/roles/{role_id}` — roles: list, show, create, update and delete (requires a token; slugs are generated automatically and kept unique)
- `/v1/users/{username}/roles` and `/v1/users/{username}/roles/{role_id}` — role assignments: list, replace (sync) and remove one role (requires a token; the account owner only)
- `/v1/permissions` and `/v1/permissions/{permission_id}` — permissions named `<resource>:<action>` (for example `users:read`): list, show, create, update and delete (requires a token; resource and action are derived from the name)
- `/v1/roles/{role_id}/permissions` and `/v1/roles/{role_id}/permissions/{permission_id}` — role grants: list, replace (sync) and revoke one permission; `/v1/users/{username}/permissions` lists a user's effective permissions through their roles (account owner only)
- `/docs` — OpenAPI documentation

With Docker: `cp backend/.env.example backend/.env && docker compose up --build`
starts Postgres, Redis, and the API (migrations run on start) at
`http://127.0.0.1:8000`. The Compose file and the image build live at the root
and in `backend/`; the frontend is not containerized yet.

## Frontend

A Next.js frontend (Pages Router, shadcn/ui, Tailwind CSS) lives in
`frontend/`. Start the API first, then:

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

The frontend is available at `http://localhost:3000` and connects to
`http://127.0.0.1:8000` by default. Set `NEXT_PUBLIC_API_URL` in
`frontend/.env.local` to use another API host. See
[`frontend/README.md`](frontend/README.md) for routes, scripts, and
architecture details.

From the repository root, `make install` installs both apps' dependencies,
and `make serve` runs the API and the frontend together.

## Commands

The `Makefile` is the entry point for running the application. Run `make` or
`make help` to list every target.

| Command                    | Description                                          |
| -------------------------- | ---------------------------------------------------- |
| `make install`             | Install backend and frontend dependencies            |
| `make serve`               | Run the API and the frontend together                |
| `make about`               | Show the application name and environment            |
| `make key-generate`        | Generate the application key in `backend/.env`       |
| `make test`                | Run the test suite                                   |
| `make unit-test`           | Run unit tests only                                  |
| `make integration-test`    | Run integration tests (real Postgres)                |
| `make coverage`            | Test suite with the 95% branch coverage gate         |
| `make lint`                | Lint both apps (Ruff, ESLint)                        |
| `make format`              | Format both apps (Ruff, Prettier)                    |
| `make types`               | Strict type checks (Pyright, TypeScript)             |
| `make typecheck`           | Strict type checks (Mypy, TypeScript)                |
| `make security`            | Bandit, ESLint security rules and license checks     |
| `make docker-check`        | Build Docker images and verify `/health`             |
| `make check`               | Run every mandatory quality gate for both apps       |
| `make ci`                  | `make check` plus security and pre-commit hooks      |
| `make migrate`             | Run every pending database migration                 |
| `make migrate-rollback`    | Roll back the latest migration                       |
| `make migrate-current`     | Show the current migration                           |
| `make migrate-history`     | Show the migration history                           |
| `make migration`           | Create a migration (`NAME="add a table"`)            |
| `make seed`                | Seed the database                                    |
| `make rbac-seed`           | Seed default RBAC roles, permissions and admin       |
| `make queue-work`          | Run the queue worker                                 |
| `make queue-status`        | Show waiting and failed job counts                     |
| `make queue-clear`         | Remove every waiting job                             |
| `make clean`               | Remove caches and build artifacts                    |

Server and worker options are passed as variables or arguments:

```bash
make serve HOST=0.0.0.0 PORT=8080 RELOAD=1
make queue-work ARGS="--once --queue mail --concurrency 8"
make test ARGS="-k queue"
```

## Authentication

Authentication uses stateless JSON Web Tokens. Register or log in to obtain
a token:

```bash
curl -X POST http://127.0.0.1:8000/v1/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"Ada","email":"ada@example.com","password":"password123"}'
```

Send the token as a bearer credential on protected routes:

```bash
curl http://127.0.0.1:8000/v1/me \
  -H "Authorization: Bearer <token>"
```

JWT settings live in `backend/src/ignite/config/auth.yaml` (`secret`, `algorithm`,
`ttl`, `issuer`). Change the secret before deploying.

## Email

Transactional email is delivered through Resend and is plain text only.
Configure the sender and API credentials in `backend/src/ignite/config/mail.yaml`:

```yaml
default: resend
from: "Ignite <noreply@example.com>"
resend:
  api_key: ""
  base_url: https://api.resend.com
```

`RESEND_API_KEY` and `MAIL_FROM` override those values from the environment.
When no API key is configured, delivery is skipped and a warning is logged.
Delivery failures are logged without failing the originating request.

## Middleware

The default stack is defined in `backend/src/ignite/app/http/middleware/` and
configured from `backend/src/ignite/config/http.yaml`:

- `CorsMiddleware` — configurable CORS and preflight handling.
- `ProfilingMiddleware` — adds a `Server-Timing` header and logs slow requests.
- `RequestLogMiddleware` — structured request logging.
- `ForceJsonMiddleware` — rejects browser/HTML requests with `406` and non-JSON bodies with `415`.

Authentication and throttling are per-route middleware, declared Laravel-style
in `backend/src/ignite/routes/api/v1/__init__.py` with `.middleware(...)`:
`authenticate` requires a valid bearer token (decoded once and cached on the
request so controllers reuse the same user), and `throttle` limits repeated
requests per client (`429` when exceeded, limits in `config/http.yaml`).

## Error handling

Every exception passes through a single handler in
`backend/src/ignite/app/exceptions/error_handler.py`, including validation failures,
HTTP exceptions, domain errors and unexpected failures. Error responses use a
consistent JSON envelope:

```json
{
  "code": "validation_error",
  "message": "The request payload is invalid.",
  "errors": {
    "email": ["Invalid email address."]
  }
}
```

Domain errors declare their own status, code and headers on the exception
class, so adding a new error does not require a new handler. The same handler
logs client failures as warnings and server failures as errors with a stack
trace, including the request method, path and status.

## Events and listeners

The application is partially event driven. Services dispatch immutable domain
events and the `EventServiceProvider` maps each event to its listeners:

| Event                 | Listeners                                           |
| --------------------- | --------------------------------------------------- |
| `UserRegistered`    | welcome email, notification, broadcast, log         |
| `UserUpdated`       | account-updated email, notification, broadcast, log |
| `UserDeleted`       | account-deleted email, notification, broadcast, log |
| `UserAuthenticated` | log                                                 |
| `UserLoggedOut`     | log                                                 |

Listeners are small single-purpose classes in `backend/src/ignite/app/listeners/`.
The account email listeners depend on the `JobDispatcher` contract and enqueue
jobs rather than sending inline, so the request returns before any external
delivery happens. Notification and broadcasting listeners depend on the
`Notifier` and `Broadcaster` contracts, so the default transports can be
replaced without touching business logic. Add a listener by registering it in
`EventServiceProvider.dispatcher()`.

## Queued jobs

Jobs are classes in `backend/src/ignite/app/jobs/` that extend `Job` and implement an
async `handle` method. Job data is stored as a validated payload, so jobs are
durable across restarts and can run in a separate worker process.

```python
from ignite.app.enums.queue import Queue
from ignite.app.jobs import Job


class ReindexDocuments(Job):
    queue = Queue.DEFAULT
    tries = 3
    backoff = (5, 30, 120)
    timeout = 60

    batch_id: int

    async def handle(self, documents: DocumentService) -> None:
        await documents.reindex(self.batch_id)
```

Queue a job by depending on the `JobDispatcher` contract:

```python
from ignite.app.contracts import JobDispatcher


class ReindexAction:
    def __init__(self, jobs: JobDispatcher) -> None:
        self.jobs = jobs

    async def execute(self, batch_id: int) -> None:
        await self.jobs.dispatch(ReindexDocuments(batch_id=batch_id))
```

Handlers may declare service dependencies in their signature. The worker
resolves each annotation from a request-scoped container before calling the
job, so handlers receive the same services as controllers and actions. Jobs
are persisted in the `jobs` table and reserved atomically by workers.

Run a worker:

```bash
make queue-work
make queue-work ARGS="--once"
make queue-work ARGS="--queue mail --concurrency 8"
```

Inspect or clear waiting jobs:

```bash
make queue-status
make queue-clear
```

Worker concurrency is configurable in `backend/src/ignite/config/queue.yaml`
(`concurrency`, `poll_interval`, `retry_after`). The worker also honours each
job's `tries`, `backoff` and `timeout` settings. Failed jobs are released for
another attempt until their tries are exhausted, then recorded in the
`failed_jobs` table for inspection (`make queue-status` shows the count).

## Garbage collection

`ignite.app.support.garbage` tunes CPython's generational collector from
`config/gc.yaml` at startup and freezes long-lived startup objects so future
collections skip them. The queue worker periodically collects cyclic garbage
off the event loop (`queue.gc_every_jobs`, default 100 processed jobs), and
the application sweeps once more at shutdown. Per-request collection is
deliberately not done: short-lived request cycles are handled efficiently by
the generational collector, and a full collection per request costs more
than it saves.

## Cache

Responses and resolutions that are expensive to recompute are cached
behind the `Cache` contract (`backend/src/ignite/app/contracts/cache.py`),
selected by `cache.default` in `backend/src/ignite/config/cache.yaml`:

- `redis` (default): shared values in Redis via `REDIS_URL`, visible to
  every web and worker process. Docker Compose starts a Redis service
  and points the app at it.
- `memory`: process-local values for development and tests.

Web side: each request reads the user row, so token revocation and deletion
take effect at once. The role and permission data for a user is cached briefly
(60 seconds) so repeated requests skip those lookups; `UserService` evicts it
whenever a user is updated, deleted, or has their tokens revoked. The cache
never holds the password hash.

AI side: chat completions are cached by model plus prompt digest
(`cache.ai_ttl`, default 3600s), so identical prompts on the same
model do not cost another model call.

Cache failures never break the calling operation: reads fall back to
the database or model, and writes are best-effort. Values are stored
as strings; callers serialize (JSON) what they cache.

## AI workflows

AI workflows run on LangGraph and LangChain. Queue a run with
`POST /v1/workflows/runs` (requires a token, throttled like the auth
endpoints); it returns `202` with the job identifier and executes in the
`ai` queue:

```bash
curl -X POST http://127.0.0.1:8000/v1/workflows/runs \
  -H "Authorization: Bearer <token>" \
  -H 'Content-Type: application/json' \
  -d '{"prompt": "Summarize Ignite", "model": "gpt-4o-mini"}'
make queue-work ARGS="--queue ai"
```

Runs are persisted: `GET /v1/workflows/runs/{run_id}` returns the status
(`queued`/`running`/`completed`/`failed`), prompt, model, response and error,
and only the owning user can read a run.

`model` is optional and defaults to `models.default` in
`backend/src/ignite/config/models.yaml`; unknown identifiers are rejected with
`422` before the run is recorded. Completions are cached per user, model,
and temperature. Provider settings live in `backend/src/ignite/config/ai.yaml`:
`OPENAI_API_KEY`, `OPENAI_BASE_URL` and `AI_TEMPERATURE` come from the
environment.

## Contracts and concerns

Contracts live in `backend/src/ignite/app/contracts/` and are bound to concrete
implementations in the service providers. Only interfaces and protocols live
here; reusable base classes such as `Factory` and `Seeder` live with the
database layer they support (`database/factories/factory.py` and
`database/seeders/seeder.py`). The default bindings are:

| Contract            | Default implementation  |
| ------------------- | ----------------------- |
| `UserRepository`  | `SqlUserRepository`   |
| `ChannelRepository` | `SqlChannelRepository` |
| `ThreadRepository` | `SqlThreadRepository` |
| `ReplyRepository` | `SqlReplyRepository` |
| `RoleRepository` | `SqlRoleRepository` |
| `PermissionRepository` | `SqlPermissionRepository` |
| `WorkflowRunRepository` | `SqlWorkflowRunRepository` |
| `UserManager`     | `UserService`         |
| `ChannelManager`  | `ChannelService`      |
| `ThreadManager`   | `ThreadService`       |
| `ReplyManager`    | `ReplyService`        |
| `RoleManager`     | `RoleService`         |
| `PermissionManager` | `PermissionService` |
| `Authenticator`   | `AuthService`         |
| `TokenService`    | `JwtService`          |
| `Hasher`          | `BcryptHasher`        |
| `EventDispatcher` | `SyncEventDispatcher` |
| `JobDispatcher`   | `QueueDispatcher`     |
| `Mailer`          | `ResendMailer`        |
| `Notifier`        | `LogNotifier`         |
| `Broadcaster`     | `LogBroadcaster`      |
| `ChatModelFactory` | `LangChainChatModelFactory` |

Transport contracts are bound by dedicated providers: `MailServiceProvider`,
`NotificationServiceProvider` and `BroadcastingServiceProvider`. Event and
listener wiring lives in `EventServiceProvider`.

Reusable model and service behavior belongs in `backend/src/ignite/app/concerns/`:
`HasTimestamps`, `DispatchesEvents` and `AuthorizesRequests`
(the base controller's authorization trait). Authorization decisions live in
`backend/src/ignite/app/policies/` (`UserPolicy`, `ChannelPolicy`, `ThreadPolicy`,
`ReplyPolicy`, `RolePolicy`, `PermissionPolicy`), mirroring Laravel: controllers call
`authorize("update", current_user, record)` and the trait raises `403` when
the policy denies it.

Print application information:

```bash
make about
```

Run database migrations:

```bash
make migrate
make migrate-rollback
```

Seed the database:

```bash
make seed
```

Migrations live in `backend/src/ignite/database/migrations/` and are executed with
Alembic through an async SQLAlchemy engine (`psycopg`). The connection is
read from `config/database.yaml`; set that to match your Postgres instance
before migrating.

```bash
make migration NAME="add a table"
```

Factories (`backend/src/ignite/database/factories/`) build model instances and
seeders (`backend/src/ignite/database/seeders/`) populate the database. The
`UserFactory`, `ChannelFactory`, `ThreadFactory`, `ReplyFactory`, and
`RoleFactory` and `PermissionFactory`, plus
the seeders that use them, are wired to the models and resolved from the
container.

Write methods (`add`/`save`/`delete`) run in a transaction by default,
managed inside the repository layer. Multi-write repository operations can
wrap their writes in the same Laravel-style transaction context manager —
committing on success, rolling back on error, nesting as SAVEPOINTs:

```python
# inside a repository method composing several writes
async with self.transaction():
    await self.save(first)
    await self.save(second)
```

## Environment

Copy the example file and adjust it for your machine:

```bash
cp backend/.env.example backend/.env
```

`backend/.env` is loaded before the YAML files and is ignored by git. Configuration
files reference environment values with `${VAR}` or `${VAR:-default}`
placeholders, so the YAML files stay the source of truth while secrets and
machine-specific settings come from the environment:

```yaml
debug: "${APP_DEBUG:-false}"
```

The main groups are `APP_*`, `DB_*`, `AUTH_*`/`JWT_*`, `MAIL_*`/`RESEND_*`,
`QUEUE_*` and `LOG_*`. See `backend/.env.example` for the complete list and
defaults.

Generate the application key after creating `backend/.env`:

```bash
make key-generate
```

The command writes a random `APP_KEY` to `backend/.env`. The application key signs
JWTs, so keep it secret and stable per environment; there is no separate JWT
secret.

## Structure

The repository holds two applications and shared tooling at the root. The
Python API and console live in `backend/`, and the Next.js web app lives in
`frontend/`. The Makefile, Compose file, CI workflows, pre-commit hooks,
and documentation stay at the root.

The backend follows a layered application structure:

| Path                                     | Purpose                                                  |
| ---------------------------------------- | -------------------------------------------------------- |
| `backend/src/ignite/bootstrap/app.py`          | Application builder                                      |
| `backend/src/ignite/bootstrap/providers.py`    | Registered providers                                     |
| `backend/src/ignite/config/*.yaml`             | Configuration files                                      |
| `backend/src/ignite/routes/api/v1/__init__.py` | API routes                                          |
| `backend/src/ignite/routes/console/`           | Console commands                                         |
| `backend/src/ignite/app/http/controllers/`     | Controllers                                              |
| `backend/src/ignite/app/rules/`                | Shared validation rules                                  |
| `backend/src/ignite/app/http/requests/`        | Validated request payloads                               |
| `backend/src/ignite/app/http/resources/`       | API resources                                            |
| `backend/src/ignite/app/http/middleware/`      | HTTP middleware                                          |
| `backend/src/ignite/app/auth/`                 | Guards and JWT tokens                                    |
| `backend/src/ignite/app/exceptions/`           | Exception classes and HTTP rendering                     |
| `backend/src/ignite/app/contracts/`            | Repository, service and infrastructure contracts         |
| `backend/src/ignite/app/concerns/`             | Reusable model and service behavior                      |
| `backend/src/ignite/app/policies/`             | Authorization policies                                   |
| `backend/src/ignite/app/providers/`            | Service providers (Dishka)                               |
| `backend/src/ignite/app/actions/`              | Single-purpose use cases                                 |
| `backend/src/ignite/app/services/`             | Business logic                                           |
| `backend/src/ignite/app/repositories/`         | Data access                                              |
| `backend/src/ignite/app/events/`               | Domain events and the dispatcher                         |
| `backend/src/ignite/app/listeners/`            | Event listeners for mail, notifications and broadcasting |
| `backend/src/ignite/app/jobs/`                 | Queued jobs                                              |
| `backend/src/ignite/app/queue/`                | Queue persistence, dispatching and workers               |
| `backend/src/ignite/app/mail/`                 | Mail messages and transports                             |
| `backend/src/ignite/app/notifications/`        | User notifications                                       |
| `backend/src/ignite/app/broadcasting/`         | Realtime broadcast transports                            |
| `backend/src/ignite/app/ai/`                   | LangChain chat models and LangGraph workflows            |
| `backend/src/ignite/app/support/`              | Keys, hashing, paths, attempt, garbage and slug helpers |
| `backend/src/ignite/app/models/`               | ORM models                                               |
| `backend/src/ignite/database/`                 | Migrations, factories, seeders                           |
| `backend/alembic.ini`                          | Alembic configuration                                    |
| `backend/tests/`                               | Unit and integration tests                               |
| `frontend/src/`                                | Next.js pages, components and API client                 |
| `docs/`                                        | Documentation site (Zensical)                            |

Configuration is read from `config/*.yaml` through a dot-notation
`config()` helper, so the YAML files stay the source of truth. Log level and
JSON output are controlled by `backend/src/ignite/config/logging.yaml` and applied
at startup by `LoggingServiceProvider`. The model catalog is configured in
`backend/src/ignite/config/models.yaml`. Queue worker concurrency and retry timing are
configured in `backend/src/ignite/config/queue.yaml`.

## Development

Install development dependencies:

```bash
make install
```

Run tests (requires a running Postgres — the suite uses a `<database>_test`
database such as `ignite_test`, created automatically and truncated between
tests; start a local PostgreSQL server — the bundled Compose `db` service
does not publish port 5432):

```bash
make test
```

Run linting, formatting and type checking:

```bash
make lint
make format
make typecheck
```

Run the complete check for both apps, including the test suite:

```bash
make check
```

The same targets cover the web app, so `make check` also lints, formats,
type-checks and builds the frontend.

## Documentation

The documentation site lives in `docs/` and is built with Zensical:

```bash
make docs-serve   # live preview at http://127.0.0.1:8000
make docs-build   # static site in site/
```

## Continuous integration

Every pull request and push to `main` runs `.github/workflows/ci.yml`:
independent, visible jobs for linting, formatting, docstrings, line
length, syntax, strict types (Pyright and Mypy), architecture,
complexity, dead code, duplication, lockfile and workflow policy,
database migrations, and the full suite on Python 3.12, 3.13, and
3.14 against a real Postgres. Unit and integration coverage from
Python 3.12 is combined and must meet the 95% branch-coverage gate.
Security (Bandit, ESLint security rules, pip-audit, runtime license policy),
package build, clean wheel-install smoke tests, and a Docker health
smoke test run in parallel. A final `ci-gate` job succeeds only when
every other job succeeds.

For branch protection, require the status check
**`Gate: All mandatory CI checks`** on `main`.

Run the same verification locally with `make ci`.

## License

This project is licensed under the MIT License.
