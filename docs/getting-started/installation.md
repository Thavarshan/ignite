# Installation

## Requirements

- Python **3.12**, **3.13**, or **3.14**
- [uv](https://docs.astral.sh/uv/) for dependency management
- Node.js **20.9+** and npm (for the frontend)
- PostgreSQL (Compose and CI use PostgreSQL 17)
- Redis (optional; the default cache driver, but the application fails
  open when Redis is unavailable; Compose uses Redis 7)
- Docker and Docker Compose (optional, for the container workflow)

## Local installation

Clone the repository and install the development environment:

```bash
git clone https://github.com/Thavarshan/ignite.git
cd ignite
make install
```

`make install` runs `uv sync --group dev` for the backend and `npm ci` for the
frontend. The backend installs the runtime dependencies, the test and quality
tooling, and Zensical (the documentation generator). The frontend installs its
locked npm packages.

## Create the environment file

```bash
cp .env.example .env
make key-generate
```

`make key-generate` writes a random `base64:` application key to
`APP_KEY` in `.env`. The key signs JWTs, so keep it stable per environment
and never commit it.

## Prepare the database

The application reads its connection from
`src/ignite/config/database.yaml`, which is overridden by `DB_*`
variables in `.env`. Make sure the configured database exists, then run
the migrations:

```bash
make migrate
```

The bundled Compose database does not publish port 5432 to the host, so
run migrations against a local PostgreSQL server or inside the Compose
network:

```bash
# Against a local PostgreSQL server on the configured host and port:
make migrate

# Or inside the Compose network, where DB_HOST resolves to the db service:
docker compose run --rm app ignite migrate
```

For a quick local demo, seed the built-in roles and permissions, configured
administrator, and the small demo workspace:

```bash
make rbac-seed
make seed-demo
```

`make seed-demo` is local-only and repeatable. It creates demo accounts
(`agent@ignite.test`, `customer@ignite.test`, and
`contributor@ignite.test`, all with password `password123`), a pending
invitation account, discussion data, activity history, and AI workflow
examples. The configured administrator defaults to
`admin@example.com` / `password123` in local development. See the
[console reference](../reference/console.md#seeding) for details.

For load testing, `make seed` also creates one million users and one million
threads (plus 25 channels and 30,000 replies). This may take several minutes
and use substantial database storage; it remains restricted to `APP_ENV=local`.

To seed only roles, permissions, grants, and the configured administrator
without demo content, use:

```bash
make rbac-seed
```

## Run the application

```bash
make serve
```

The API is available at `http://127.0.0.1:8000`:

| URL | Purpose |
| --- | --- |
| `GET /health`, `GET /up` | Database readiness probes |
| `GET /docs` | Swagger UI |
| `GET /redoc` | ReDoc |
| `GET /openapi.json` | OpenAPI document |
| `POST /v1/register` | Create a user and receive a JWT |
| `POST /v1/login` | Authenticate and receive a JWT |

`make serve` also starts queue workers for `default` and `mail`, plus a
separate worker for `ai`. Queued emails and background jobs are therefore
processed without starting another terminal. The AI worker defaults to
concurrency `2`; override it with `make serve AI_QUEUE_CONCURRENCY=4`.

Override the bind address or enable auto-reload:

```bash
make serve HOST=0.0.0.0 PORT=8080 RELOAD=1
```

## Run the frontend

The Vite + React frontend source lives in `src/ignite/resources/js`; its
production build is written to the root `public` directory. With the API
running, start the development server from the repository root:

```bash
make serve-web
```

Open `http://localhost:3000`. The frontend reads `VITE_API_URL` at build
time from the root `.env`; development defaults to `http://127.0.0.1:8000`
and production builds call the same origin. `make serve` starts the API,
Vite, and queue workers together. In production, build with
`npm run build`; FastAPI serves the built assets and SPA fallback when
`APP_ENV=production` and the build exists (or when `FRONTEND_ENABLED=true`).
See [Frontend](../guide/frontend.md) for routes, auth flow, and the API
client.

## Run a queue worker

`make serve` starts the default/mail and AI workers along with the API and
frontend. To run a worker separately instead:

```bash
make queue-work
```

Process a single batch and exit:

```bash
make queue-work ARGS="--once"
```

Drain only a specific queue:

```bash
make queue-work ARGS="--queue ai --concurrency 2"
```

## Docker

Build and start Postgres, Redis, and the application:

```bash
cp .env.example .env
docker compose up --build
```

The application container runs `ignite migrate` before starting the
server, waits for Postgres and Redis to become healthy, and exposes the
API on `http://127.0.0.1:8000`.

!!! note "Queue worker in Docker"
    `docker-compose.yml` starts the HTTP application only. Run a worker
    as a separate service or process in production, for example:

    ```bash
    docker compose run --rm app ignite queue:work
    ```

## Documentation site

The documentation in `docs/` is built with Zensical. Zensical is part of
the development dependency group:

```bash
make docs-serve   # live preview at http://127.0.0.1:8000
make docs-build   # build the static site into site/
```

You can also call the tool directly:

```bash
uv run zensical serve
uv run zensical build --strict
```

## Next steps

- Follow the [Quick start](quick-start.md) to register a user and run a
  workflow.
- Read [Configuration](configuration.md) to understand the YAML and
  environment layering.
- Browse the [API reference](../api/index.md) for endpoint contracts.
