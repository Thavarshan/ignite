# Project structure

Ignite follows a layered application structure. Delivery code (HTTP and
console) depends on the application layer; the application layer depends
on contracts and domain models; persistence and infrastructure sit behind
those contracts.

## Top level

```text
.
├── src/ignite/                     # Python application and bundled web resources
│   ├── app/                        # Layered application, HTTP API and console
│   ├── bootstrap/                  # Dishka container and app factory
│   ├── config/                     # YAML configuration
│   ├── database/                   # Models, migrations, factories, seeders
│   ├── resources/
│   │   ├── css/globals.css         # Tailwind CSS theme and utilities
│   │   └── js/                     # Vite + React SPA source and tests
│   └── routes/                     # API and console route declarations
├── public/                         # Vite build output (generated, ignored)
├── tests/
│   ├── integration/                # API, database, queue, AI tests
│   └── unit/                       # Focused unit tests
├── docs/                           # Markdown documentation (this site)
├── src/ignite/tooling/             # Repository quality checks
├── alembic.ini                     # Alembic configuration
├── Dockerfile                      # Production image (builds the Vite frontend)
├── hatch_build.py                  # Maps root public into the Python wheel
├── pyproject.toml                  # Python dependencies and tool configuration
├── package.json                    # Frontend dependencies and scripts
├── vite.config.ts                  # Vite build and dev-server configuration
├── .github/                        # CI workflows and dependency updates
├── docker-compose.yml              # Postgres, Redis, application
├── Makefile                        # Developer and operations commands
├── zensical.toml                   # Documentation site configuration
└── .pre-commit-config.yaml         # Repository hooks
```

The frontend is not a separate workspace: its source sits under
`src/ignite/resources/js` (with shared styles in `src/ignite/resources/css`),
Vite emits the production build into the root `public`, and FastAPI
serves that build through `src/ignite/app/http/frontend.py`.

## Source tree

```text
src/ignite/
├── __main__.py                     # `ignite` console entry point
├── bootstrap/
│   ├── __init__.py                 # Container factory export
│   ├── app.py                      # create_app: production ASGI factory
│   ├── container_factory.py        # create_container: Dishka container factory
│   └── providers.py                # Registered provider list
├── config/                         # YAML configuration files only
├── routes/
│   ├── __init__.py                 # Route facade and /v1 router
│   ├── api/v1/__init__.py          # Endpoint declarations
│   └── console/__init__.py         # Named console commands
├── tooling/                        # Repository checks (python -m ignite.tooling)
├── database/
│   ├── __init__.py                 # Declarative Base and URL builder
│   ├── factories/                  # Model factories
│   ├── migrations/                 # Alembic environment and revisions
│   └── seeders/                    # Database seeders
└── app/
    ├── actions/                    # Single-purpose use cases
    ├── ai/                         # Chat models, factory, LangGraph graph
    ├── auth/                       # Guards, JWT service, AuthResult
    ├── broadcasting/               # Broadcast transports
    ├── cache/                      # Cache keys and backends
    ├── concerns/                   # Reusable behavior (timestamps, events, authorization)
    ├── contracts/                  # Protocols for infrastructure and services
    ├── events/                     # Immutable domain events and dispatcher
    ├── exceptions/                 # Domain errors and the central handler
    ├── foundation/                 # Application builder and config loader
    ├── http/
    │   ├── controllers/            # Request handlers (including health)
    │   ├── middleware/             # Global and per-route middleware
    │   ├── requests/               # Validated request payloads
    │   └── resources/              # Response serializers
    ├── jobs/                       # Queueable job classes
    ├── listeners/                  # Event listeners
    ├── mail/                       # Mail messages and transports
    ├── models/                     # SQLAlchemy ORM models
    ├── notifications/              # Notification value objects and transports
    ├── observability/              # Prometheus metrics, Sentry errors, OpenTelemetry traces
    ├── policies/                   # Authorization policies
    ├── providers/                  # Dishka service providers
    ├── queue/                      # Persistence, dispatch, worker
    ├── repositories/               # SQLAlchemy data access
    ├── rules/                      # Shared validation rules
    ├── services/                   # Business logic
    └── support/                    # Config loader and repository, helpers, GC, keys
```

## Layer responsibilities

| Layer | Location | Responsibility |
| --- | --- | --- |
| Delivery | `app/http`, `routes` | Parse HTTP, validate input, serialize output |
| Application | `app/actions`, `app/services` | Orchestrate use cases and business rules |
| Domain | `app/models`, `app/events`, `app/policies` | Data shape, events, authorization decisions |
| Contracts | `app/contracts` | Protocols the application depends on |
| Infrastructure | `app/repositories`, `app/queue`, `app/mail`, `app/ai`, `app/cache` | Databases, queues, transports, models |
| Composition | `bootstrap`, `app/providers` | Build the object graph |
| Configuration | `config` | YAML defaults and environment overrides |

## Import boundaries

Architecture contracts in `pyproject.toml` enforce these rules with
`lint-imports`:

- `ignite.app.support.repository` and `ignite.app.foundation.loader` do not
  import HTTP, providers, bootstrap, database, or route packages.
- `ignite.app.contracts` does not import HTTP, providers, bootstrap, or
  routes.
- `ignite.app.models` does not import actions, HTTP, providers, services,
  bootstrap, or routes.
- `ignite.app.http` does not import providers, repositories, or
  bootstrap.
- Application packages are acyclic, with documented exceptions for
  type-only imports and the services/ai seam.

Run `make architecture` after changing dependencies between packages.

## Naming conventions

| Kind | Convention | Example |
| --- | --- | --- |
| Controller | `<Name>Controller` | `UserController` |
| Action | `<Verb><Noun>Action` | `RegisterUserAction` |
| Service | `<Noun>Service` | `AuthService` |
| Repository | `Sql<Noun>Repository` | `SqlUserRepository` |
| Request | `<Verb><Noun>Request` | `UpdateUserRequest` |
| Resource | `<Noun>Resource` | `UserResource` |
| Event | `<Noun><PastTenseVerb>` | `UserRegistered` |
| Listener | `<Verb><Noun>` | `SendWelcomeEmail` |
| Job | `<Verb><Noun>Job` | `RunWorkflowJob` |
| Policy | `<Noun>Policy` | `WorkflowRunPolicy` |
| Provider | `<Area>ServiceProvider` | `QueueServiceProvider` |
