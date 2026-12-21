# Ignite

🎫 Building an AI-powered customer support platform for conversations,
ticket workflows, and human-in-the-loop assistance.

Ignite is an open-source customer support platform in development, built
on FastAPI, Dishka, SQLAlchemy, LangChain, and LangGraph with a Vite +
React single-page frontend served by FastAPI. It is evolving from a community discussion platform into a
multi-tenant support workspace: customers raise tickets and
conversations, agents work them with AI assistance, and administrators
control routing, permissions, and automation.

AI in Ignite is assistive by design. Models classify, summarise, draft,
and retrieve; people approve, edit, escalate, and send. The AI layer is
model-provider agnostic — models sit behind a catalog and contracts, so
no single provider is a permanent dependency.

!!! note "Implemented vs. planned"
    This site distinguishes the two throughout. The foundations below are
    implemented today. Tickets as a first-class product surface,
    knowledge-base RAG, AI agents, and the rest of the support roadmap
    are planned — see the [product overview](product/overview.md) and
    [roadmap](product/roadmap.md).

## What is included today

- **HTTP API** — versioned `/v1` routes, JSON-only middleware, CORS,
  request logging, profiling, and per-route authentication/throttling.
- **JWT authentication** — stateless bearer tokens with token-version
  revocation, cached user resolution, and a central error envelope.
- **Access control** — seeded `admin`, `agent`, and `user` roles,
  `<resource>:<action>` permissions, and policy checks on every request.
- **Conversations** — channels, threads, and replies, including a
  reserved `support` channel that assigns threads to the least-loaded
  agent. These are today's conversation primitives; a ticket system is
  planned on top of them.
- **AI workflows** — LangGraph graphs backed by LangChain chat models,
  persisted workflow runs, and per-user cached completions.
- **Durable queue** — database-backed jobs with atomic reservation,
  configurable retries/backoff/timeouts, dependency injection, and a
  `failed_jobs` record.
- **Domain events** — immutable events dispatched to mail, notification,
  broadcast, and logging listeners.
- **Transports** — Resend email, logging mail/notification/broadcaster
  implementations, Redis or in-memory caching.
- **Database tooling** — async SQLAlchemy repositories, Alembic
  migrations, factories, and seeders.
- **Quality gates** — strict typing, linting, architecture contracts,
  documentation coverage, security scans, and a 95% branch-coverage gate.

## Documentation map

| Section | Use it for |
| --- | --- |
| [Product overview](product/overview.md) | Vision, principles, and implemented-vs-planned status |
| [Roadmap](product/roadmap.md) | What is planned, and in what order |
| [Installation](getting-started/installation.md) | Local prerequisites and setup |
| [Quick start](getting-started/quick-start.md) | Run the API and queue a workflow |
| [Configuration](getting-started/configuration.md) | YAML files, `.env`, and environment overrides |
| [Usage guide](guide/application.md) | Extending the application layer by layer |
| [API reference](api/index.md) | Endpoint contracts, payloads, and errors |
| [Reference](reference/contracts.md) | Contracts, configuration, commands, architecture |

## At a glance

```text
HTTP request
  └─ global middleware (CORS, profiling, logging, JSON enforcement)
      └─ per-route middleware (authenticate, throttle)
          └─ controller
              └─ action
                  └─ service
                      └─ repository ── SQLAlchemy ── Postgres
                          │
                          ├─ events ── listeners ── jobs / mail / notifications
                          └─ cache ── Redis or memory

Queued AI run
  └─ worker ── LangGraph graph ── chat model (catalog-selected)
```

## Status

Ignite is alpha software. The API and internal contracts may change
between releases. See [Known limitations](reference/limitations.md) for
behaviour that is intentionally documented but not yet hardened.

## License

Ignite is released under the MIT License.
