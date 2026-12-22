# Ignite

[![CI](https://github.com/Thavarshan/ignite/actions/workflows/ci.yml/badge.svg)](https://github.com/Thavarshan/ignite/actions/workflows/ci.yml)
[![Docs](https://github.com/Thavarshan/ignite/actions/workflows/docs.yml/badge.svg)](https://github.com/Thavarshan/ignite/actions/workflows/docs.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](pyproject.toml)

🎫 Building an AI-powered customer support platform for conversations, ticket
workflows, and human-in-the-loop assistance.

Ignite is evolving from a community discussion platform into an open-source
platform for customer support operations: multi-tenant workspaces, support
tickets and conversations, team assignment and routing, and AI assistance
for classification, suggested responses, and resolution — with humans in
control of what is sent and executed.

**[Read the documentation](https://thavarshan.github.io/ignite/)**

> **Status: alpha, in active development.** The support-ticket product
> described above is the direction of travel, not a finished feature set.
> The table under [Key capabilities](#key-capabilities) separates what is
> implemented today from what is planned, and the
> [roadmap](docs/product/roadmap.md) describes the order of work.

## Product overview

Support teams today juggle inboxes, shared documents, and ad-hoc queues.
Ignite aims to give a team one place to receive customer conversations,
route them to the right people, and use AI to do the repetitive parts —
triaging, summarising, drafting, and retrieving answers from a knowledge
base — while keeping approval, escalation, and accountability with people.

The guiding idea is *AI-assisted, human-accountable*: models propose,
draft, and retrieve; agents approve, edit, and send; every automated step
can be audited back to a run, a prompt, and a person.

## Key capabilities

### Implemented today

- **Accounts and access control** — JWT authentication with revocation,
  role-based access control (`admin`, `agent`, `user` roles seeded by
  `make rbac-seed`), and `<resource>:<action>` permissions enforced by
  policies on every request.
- **Conversations** — channels, threads, and replies over a versioned JSON
  API (`/v1`). A reserved `support` channel already load-balances new
  threads to the least-loaded agent; support threads are visible only to
  their author, the assigned agent, and administrators. These are the
  current conversation primitives a ticket system will build on — they are
  not yet a ticket system.
- **Durable background work** — a database-backed queue with atomic
  reservation, retries, backoff, timeouts, and a `failed_jobs` record;
  domain events delivered to mail, notification, and logging listeners.
- **AI workflow runs** — queue a prompt, execute it on a worker through a
  LangGraph graph backed by a LangChain chat model, and read the persisted
  result (`POST`/`GET /v1/workflows/runs`). Completions are cached per
  user, model, and temperature. The model catalog lives in
  `src/ignite/config/models.yaml` and is provider-configurable via
  `OPENAI_API_KEY` / `OPENAI_BASE_URL`.
- **Web application** — a Vite + React single-page app under
  `src/ignite/resources/js` with sign-in, registration, a channel directory,
  thread pages, an AI workflows page, and admin screens for users, roles,
  and permissions. Vite builds it into the root `public` directory, which
  FastAPI serves with SPA fallback in production.
- **Engineering gates** — strict typing (Pyright and Mypy), linting,
  architecture contracts, and a 95% branch-coverage requirement enforced
  in CI for both applications.

### Planned

- Multi-tenant workspaces and organisations.
- A first-class ticket model: statuses, priorities, assignees, SLAs, and
  ticketing views for customers, agents, and administrators.
- AI classification and prioritisation of incoming tickets.
- AI-drafted responses and resolution suggestions, with human approval
  before anything is sent.
- Knowledge bases with retrieval-augmented generation (RAG).
- AI agents with controlled, auditable tool execution, plus
  human-in-the-loop approval and escalation.
- Persistent, checkpointed multi-step workflow execution.
- Audit trails, usage tracking, and operational dashboards.
- Integrations with external customer communication channels.

Planned items are product objectives. Nothing in this list should be read
as implemented until the roadmap and release notes say so.

## Product philosophy

- **Human-in-the-loop by default.** AI output is a draft until a person
  approves it. Escalation to a human is a normal path, not a failure.
- **Provider-agnostic AI.** Models sit behind contracts and a catalog.
  No single provider is a permanent product dependency.
- **Durable before clever.** Long-running AI work belongs on the queue,
  persisted and inspectable, not in a request handler.
- **Auditable operations.** Runs, jobs, events, and permissions leave a
  record a team can review later.
- **Boring, proven foundations.** FastAPI, PostgreSQL, Redis, and
  LangGraph — composed explicitly, tested strictly.

## Architecture overview

Ignite is a layered, dependency-injected application with a Python API in
`src/ignite` and a Vite + React web app in `src/ignite/resources/js`, sharing
tooling at the root. The production Vite build is emitted to the root
`public` directory and served by FastAPI alongside the JSON API.

```text
Browser (Vite + React SPA, src/ignite/resources/js)
  └─ FastAPI HTTP layer (SPA assets + JSON API under /v1)
      └─ middleware → controller → action → service → repository
          └─ PostgreSQL (SQLAlchemy/Alembic)
          ├─ events → listeners → queue jobs / mail / notifications
          ├─ Redis cache (or in-memory in development)
          └─ queue worker → LangGraph workflow → chat model
```

The backend follows a layered structure — routes, controllers, validated
request payloads, resources, middleware, policies, actions, services,
repositories, contracts, events, listeners, jobs, models, and migrations —
with Dishka as the composition root and import-linter contracts enforcing
layer boundaries. See [Architecture](docs/reference/architecture.md) and
the [project structure](docs/getting-started/structure.md) for details.

## Technology stack

| Area | Choices |
| --- | --- |
| Backend | Python 3.12+, FastAPI, SQLAlchemy, PostgreSQL, Alembic, Redis, Dishka |
| AI | LangChain, LangGraph (provider-agnostic through a model catalog) |
| Frontend | Vite, React 19, TypeScript, Tailwind CSS, shadcn/ui, Radix UI, Lucide |
| Tooling | uv, GNU Make, Docker Compose, Pre-commit |
| Quality | Ruff, Pyright, Mypy, pytest, ESLint, Vitest, Playwright |
| Documentation | Zensical (`docs/`, `zensical.toml`) |

## Screenshots

Screenshots and a hosted demo are not published yet. Once the ticket
experience lands, this section will carry captures of the customer, agent,
and administrator views.

## Installation

Requirements: Python 3.12–3.14, [uv](https://docs.astral.sh/uv/),
Node.js 20.9+ with npm, PostgreSQL, and (optionally) Docker.

```bash
git clone https://github.com/Thavarshan/ignite.git
cd ignite
make install
cp .env.example .env
make key-generate
```

`make install` installs backend dependencies with uv and frontend
dependencies with npm (including the Playwright browser).
`make key-generate` writes the application key that signs JWTs to
`.env`; keep it secret and stable per environment.

Prepare the database, then seed roles and the default administrator:

```bash
make migrate
make seed-demo   # small demo data
# make seed      # optional: also creates 1M users and 1M threads for load testing
```

## Local development

```bash
make serve       # API at http://127.0.0.1:8000, frontend at http://localhost:3000
```

`make serve` also starts workers for the `default`/`mail` queues and the
separate `ai` queue, so queued emails and background work are processed while
developing. Set `AI_QUEUE_CONCURRENCY` to change the AI worker concurrency
(default `2`). To run only the default and mail worker separately, use
`make queue-work`.

The frontend reads `VITE_API_URL` at build time (development defaults to
`http://127.0.0.1:8000` and production builds call the same origin); set
it in the root `.env` to point the browser client at another API host.
Interactive API documentation is at `http://127.0.0.1:8000/docs` once the
API is running.

Useful everyday targets: `make about`, `make migrate`,
`make migrate-rollback`, `make migration NAME="add a table"`,
`make queue-status`, `make queue-clear`. Run `make help` for the full list.

## Configuration

Configuration lives in YAML under `src/ignite/config/` and is
overridden from the root `.env` (see `.env.example` for every
variable). The main groups are `APP_*`, `DB_*`, `AUTH_*`/`JWT_*`,
`MAIL_*`/`RESEND_*`, `QUEUE_*`, `LOG_*`, and the AI provider settings
(`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `AI_TEMPERATURE`). The JWT secret is
the application key — there is no separate JWT secret.

## Testing and quality checks

```bash
make test             # backend + frontend tests, including Playwright e2e
make unit-test        # unit tests only
make integration-test # against real PostgreSQL/Redis
make coverage         # with the enforced 95% branch-coverage gates
make lint             # Ruff and ESLint
make format           # Ruff and Prettier
make types            # Pyright and TypeScript
make typecheck        # Mypy and TypeScript
make check            # every mandatory quality gate for both apps
make ci               # make check plus security, lockfile, hooks, and Docker checks
```

`make test` needs a reachable PostgreSQL (the suite uses an
`<database>_test` database). CI (`.github/workflows/ci.yml`) runs these
gates on every pull request, ending with the
**`Gate: All mandatory CI checks`** job.

## Docker development

```bash
cp .env.example .env
docker compose up --build
```

PostgreSQL, Redis, and the API (migrations run on start) are served at
`http://127.0.0.1:8000`. The Docker image builds the Vite frontend and
FastAPI serves the built SPA from `public`. Queue
workers are not started by Compose; run one with
`make queue-work ARGS="--queue ai"` or
`docker compose run --rm app ignite queue:work`. Verify the image with
`make docker-check`.

## Documentation

The documentation site lives in `docs/` and is built with Zensical:

```bash
make docs-serve   # live preview
make docs-build   # static site in site/ (strict link checking)
```

Start with the [product overview](docs/product/overview.md), the
[roadmap](docs/product/roadmap.md), and the
[API reference](docs/api/index.md). The homepage is
<https://ignite.thavarshan.com>.

## Roadmap

1. **Foundations (in progress)** — conversations, RBAC, durable queue, and
   persisted AI workflow runs (implemented; see above).
2. **Tickets** — first-class ticket model with routing, assignment,
   statuses, and priorities for customers, agents, and administrators.
3. **AI assistance** — classification, prioritisation, drafted replies,
   and knowledge-base retrieval (RAG) behind human approval.
4. **Agents and operations** — controlled tool execution, checkpointed
   multi-step workflows, audit trails, usage tracking, and integrations.

The [roadmap document](docs/product/roadmap.md) is the detailed version;
dates are deliberately absent — items land when they are tested.

## Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) for the
development setup and quality gates, and use the issue templates for bug
reports and feature requests. Keep changes focused, add tests for new
behaviour, and update the documentation when behaviour changes.

## Security

Please do not report vulnerabilities in public issues. Follow
[SECURITY.md](SECURITY.md) to report them privately to the maintainers.

## License

Ignite is released under the [MIT License](LICENSE).
