# Deployment

Ignite is a standard ASGI application plus a separate queue worker. The
repository includes a Docker image and a Compose stack for Postgres,
Redis, and the app.

## Container image

`Dockerfile` uses a multi-stage build:

1. A Node 22 stage installs the locked npm packages and runs `npm run build`,
   producing the Vite SPA in the root `public` directory.
2. A `uv` stage copies that build into the Python build, where the Hatch hook
   maps it to `ignite/resources/public`, and installs the locked production
   dependencies into `/app/.venv`.
3. A slim Python 3.12 image copies the virtual environment, source, and built
   `public` directory, creates a writable `storage/` directory for the runtime
   user, and serves the packaged API and SPA through `PYTHONPATH=/app/src`.
   Migrations ship inside the package.

The default command is:

```bash
ignite serve --host 0.0.0.0 --port 8000
```

Set `--workers N` (or `WEB_CONCURRENCY`) to run several uvicorn processes
per container. The image's `HEALTHCHECK` and the Compose app service both
probe `GET /up`, which also checks the database.

The image does not run migrations automatically; Compose overrides the
command for that.

## Compose stack

```bash
cp .env.example .env
# Edit APP_KEY, secrets, and Redis/DB settings.
docker compose up --build
```

Services:

| Service | Image | Purpose |
| --- | --- | --- |
| `db` | `postgres:17-alpine` | Application database |
| `redis` | `redis:7-alpine` | Shared cache |
| `app` | Local build | Migrations, then HTTP server |

The app waits for healthy Postgres and Redis. Its command is:

```bash
ignite migrate && ignite serve --host 0.0.0.0 --port 8000
```

Compose builds the frontend and serves the SPA from the app service,
enabling it by default (`FRONTEND_ENABLED=true`) alongside the API. Set
`VITE_API_URL` in `.env` before `docker compose up --build` to bake another
API origin into the browser build.

!!! note "Redis URL inside Compose"
    `.env.example` sets `REDIS_URL=redis://127.0.0.1:6379/0` for
    local use. The Compose service sets `REDIS_URL` itself, to the `redis`
    service, and that value takes precedence over the file. To use a
    different Redis, export `REDIS_URL` in your shell before running
    Compose. The cache fails open, so a misconfigured URL degrades silently
    rather than crashing.

## Run the worker

The Compose app service is only the web process. Run at least one worker
in production:

```bash
docker compose run --rm app ignite queue:work
```

Or add a dedicated service with the same image and environment.

Recommended split when AI jobs are slow:

```bash
ignite queue:work --queue mail --concurrency 4
ignite queue:work --queue ai --concurrency 2
```

Each process opens its own database engine and Redis client.

## Production checklist

### Secrets and settings

- Generate a stable `APP_KEY` (`make key-generate`) and keep it secret.
- Tokens are signed with `APP_KEY`; rotate it only with a planned
  re-login, since changing it invalidates every issued token.
- Set `APP_ENV=production` and `APP_DEBUG=false`.
- Decide on `AUTH_REGISTRATION`. Unset, it is `closed` outside `local`, so
  only an administrator can create users. Set `open` for public sign-up.
- Set `ADMIN_PASSWORD` before running `ignite rbac:seed`. It is required
  outside the `local` environment.
- Set `HTTP_TRUST_PROXY=true` only behind a proxy that appends the address it
  received the request from to `X-Forwarded-For`, and set
  `HTTP_TRUSTED_PROXIES` to the number of such proxies (default `1`). The
  client address is the entry that many places from the right; anything to its
  left is client-controlled and ignored. Without it, every client shares the
  proxy's rate limit.
- Keep `PROFILING_ENABLED=false` (the default) unless you need the
  `Server-Timing` header.
- Set `LOG_LEVEL=INFO` and `LOG_JSON=true` for structured logs.
- Logs are also written to `storage/logs/ignite.log` (`LOG_PATH`). The file
  grows without rotation, so point `LOG_PATH` at a writable volume or rely on
  the platform's console capture.
- Set `CACHE_DRIVER=redis` and a reachable `REDIS_URL`.
- Set `OPENAI_API_KEY` before accepting workflow requests.
- Set `RESEND_API_KEY` or switch `MAIL_MAILER=log` intentionally.
- Set `CORS_ALLOW_ORIGINS` to the browser origins that call the API.
- Set `FRONTEND_ENABLED=true` when serving the build behind a proxy path that
  does not use automatic production detection, or set `FRONTEND_ENABLED=false`
  if a separate web server serves the static SPA build. Set
  `FRONTEND_API_URL` (or `APP_API_URL`) to the public API origin allowed by CSP.
- Set `VITE_API_URL` in `.env` before building the image so the browser client
  uses the public API origin; Compose passes it as a build argument.
  Rebuild the image after changing it.

### Database

- Use a managed or backed-up PostgreSQL instance.
- Run `ignite migrate` as a release step, not from every web replica.
- Keep `DB_POOL_SIZE` and `DB_MAX_OVERFLOW` within the database's
  connection budget across web and worker processes.
- Restrict access to `jobs`, `failed_jobs`, and `workflow_runs`; job
  payloads are trusted by the worker's import-based resolver.

### Queue

- Run workers as supervised, restartable processes.
- Keep `QUEUE_RETRY_AFTER` above the longest job timeout. The default of
  `300` seconds is above the AI job's 120-second timeout.
- Monitor `failed_jobs` and worker logs.
- The default worker processes `default` and `mail` only. Run AI work in its
  own process with `ignite queue:work --queue ai`, so long model calls cannot
  delay mail.
- Allow workers to finish or fail in-flight jobs before termination. A
  hard stop leaves reservations until `retry_after`.

### AI

- Cached completions are scoped to the owning user, model, and sampling
  temperature. They are still stored in Redis, so restrict Redis access when
  prompts are sensitive.
- Set `AI_TEMPERATURE` to a numeric value; invalid values fail when the
  model is constructed, inside the worker.

### HTTP

- Terminate TLS at a reverse proxy or load balancer.
- Proxy `GET /health` (or `/up`) for readiness. Do not send
  `Accept: text/html`; health routes are not exempt from JSON
  enforcement.
- Add request IDs and access logs at the proxy if you need them; the
  built-in request logger records method, path, status, and duration.
- The throttle uses the raw client address and DB-backed fixed windows.
  Behind a proxy, all clients may share the proxy address unless the proxy
  rewrites the connection address.

## Scaling

- The web tier is stateless apart from the shared database and cache. Add
  replicas behind a load balancer.
- Workers scale independently by queue.
- Postgres is the queue bottleneck under high dispatch rates; monitor
  locks and index health on `jobs`.
- Redis is an optimization. The application continues without it, but
  user and chat cache hit rates drop and invalidations become
  best-effort.

## Observability

Structured logs are emitted through `structlog`. Key events include:

| Event | Meaning |
| --- | --- |
| `request` | Completed HTTP request |
| `slow_request` | Request exceeded the profiling threshold |
| `request_rejected` / `request_failed` | Error handling |
| `job_dispatched` | Job persisted |
| `job_processed` | Job completed |
| `job_released` | Job scheduled for retry |
| `job_failed` | Job exhausted attempts |
| `workflow_completed` | AI response produced |
| `mail_sent` | Mail delivered or logged |
| `notification_sent` | Notification delivered or logged |
| `event_broadcast` | Broadcast emitted |
| `garbage_collected` | Worker GC ran |

The `Server-Timing` response header exposes request duration to browsers
and proxies.

### Metrics

Prometheus metrics are served at `GET /metrics` when `METRICS_ENABLED` is
`true`. It is off by default. The endpoint is not authenticated, so enable
it only where the reverse proxy or the network restricts it.

| Metric | Labels | Meaning |
| --- | --- | --- |
| `http_requests_total` | `method`, `route`, `status` | Completed requests |
| `http_request_duration_seconds` | `method`, `route` | Request latency histogram |
| `jobs_processed_total` | `queue`, `job`, `outcome` | Job outcomes: `completed`, `released`, `failed` |

`route` is the path template (`/v1/users/{username}`), so cardinality stays
bounded. Unmatched requests are labelled `unmatched`. Alert on the rate of
`status="5xx"` responses and of `outcome="failed"` jobs.

### Error reporting

Set `SENTRY_DSN` to report unhandled server errors and failed jobs to
Sentry. Nothing is sent while it is empty. `SENTRY_TRACES_SAMPLE_RATE` sets
the share of transactions sent as performance traces; it defaults to `0.0`.

### Tracing

Set `OTEL_ENABLED=true` and `OTEL_EXPORTER_OTLP_ENDPOINT` to export
OpenTelemetry spans for each HTTP request over OTLP/HTTP. `OTEL_SERVICE_NAME`
names the service (default `ignite`).

## Backups and recovery

- Back up Postgres on a schedule. The `jobs` and `workflow_runs` tables
  contain application state that is not reproducible.
- Failed jobs stay in `failed_jobs` until you requeue them with
  `ignite queue:retry` or delete them with `ignite queue:forget <id>`.
- Deleting a user deletes their workflow runs (`ON DELETE CASCADE`). Export
  runs first if you need to keep them.
