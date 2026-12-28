# Configuration reference

Configuration is loaded once per process from
`src/ignite/config/*.yaml`, with `${VAR}` placeholders resolved from the
environment. A `.env` file in the repository root is loaded first without overriding
existing process variables.

## `app.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `app.name` | `APP_NAME` | `Ignite` | FastAPI title and console label |
| `app.env` | `APP_ENV` | `production` | Environment label; `local` enables development-only behaviour |
| `app.debug` | `APP_DEBUG` | `false` | FastAPI debug mode |
| `app.key` | `APP_KEY` | empty | Application key; JWT fallback secret |
| `app.url` | `APP_API_URL` | `http://localhost:8000` | Base URL of the API; public disk URLs are built from it |
| `app.web_url` | `APP_WEB_URL` | `http://localhost:3000` | Address of the web app; invitation links point here |

## `auth.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `auth.default` | `AUTH_GUARD` | `api` | Active guard name |
| `auth.registration` | `AUTH_REGISTRATION` | empty | `open` or `closed`. Empty is open for `APP_ENV=local`, closed otherwise |
| `auth.guards.api.algorithm` | `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `auth.guards.api.ttl` | `JWT_TTL` | `3600` | Token lifetime in seconds |
| `auth.guards.api.issuer` | `JWT_ISSUER` | `ignite` | Required `iss` claim |
| `auth.password_reset.ttl_seconds` | `AUTH_PASSWORD_RESET_TTL` | `3600` | Password reset token lifetime in seconds |

## `cache.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `cache.default` | `CACHE_DRIVER` | `redis` | `redis`, `memory`, or a fallback to Redis |
| `cache.prefix` | — | `ignite` | Redis key prefix |
| `cache.ai_ttl` | — | `3600` | Seconds a chat completion is cached |
| `cache.user_ttl` | `CACHE_USER_TTL` | `60` | Seconds a user's role and permission data is cached |
| `cache.redis.url` | `REDIS_URL` | `redis://127.0.0.1:6379/0` | Redis connection URL |

## `database.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `database.default` | `DB_CONNECTION` | `postgres` | Connection name |
| `database.echo` | `DB_ECHO` | `false` | Log SQL statements |
| `database.rate_limit_pool_size` | `DB_RATE_LIMIT_POOL_SIZE` | `5` | Connections reserved for rate limit counters, which commit on their own |
| `database.connections.postgres.driver` | `DB_DRIVER` | `postgresql+psycopg` | SQLAlchemy driver |
| `database.connections.postgres.host` | `DB_HOST` | `127.0.0.1` | Database host |
| `database.connections.postgres.port` | `DB_PORT` | `5432` | Database port |
| `database.connections.postgres.database` | `DB_DATABASE` | `ignite` | Database name |
| `database.connections.postgres.username` | `DB_USERNAME` | `postgres` | Database user |
| `database.connections.postgres.password` | `DB_PASSWORD` | empty | Database password |
| `database.connections.postgres.pool_size` | `DB_POOL_SIZE` | `10` | SQLAlchemy pool size |
| `database.connections.postgres.max_overflow` | `DB_MAX_OVERFLOW` | `20` | Pool overflow |

Tests use the same connection with the database name suffixed by `_test`.

## `gc.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `gc.enabled` | `GC_ENABLED` | `true` | Apply GC configuration |
| `gc.freeze_on_start` | `GC_FREEZE_ON_START` | `true` | Freeze startup objects |
| `gc.threshold0` | `GC_THRESHOLD0` | `700` | Generation 0 threshold |
| `gc.threshold1` | `GC_THRESHOLD1` | `10` | Generation 1 threshold |
| `gc.threshold2` | `GC_THRESHOLD2` | `10` | Generation 2 threshold |

## `http.yaml`

| Key | Default | Description |
| --- | --- | --- |
| `http.cors.allow_origins` | `CORS_ALLOW_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated browser origins |
| `http.cors.allow_methods` | `["*"]` | Allowed methods |
| `http.cors.allow_headers` | `["*"]` | Allowed headers |
| `http.cors.expose_headers` | `[]` | Exposed response headers |
| `http.cors.allow_credentials` | `false` | Allow credentials |
| `http.cors.max_age` | `600` | Preflight cache seconds |
| `http.profiling.enabled` | `PROFILING_ENABLED` | `false` | Add `Server-Timing` |
| `http.profiling.slow_request_ms` | `500` | Slow-request log threshold |
| `http.profiling.header` | `Server-Timing` | Timing header name |
| `http.json.ignore_paths` | `["/docs","/redoc","/openapi.json"]` | Paths exempt from JSON enforcement |
| `http.frontend.enabled` | `FRONTEND_ENABLED` | empty | Serve the built SPA; empty auto-enables in production when the built `index.html` exists |
| `http.frontend.public_dir` | `FRONTEND_PUBLIC_DIR` | empty | Built SPA directory; defaults to root `public` (or the packaged `ignite/resources/public`) |
| `http.frontend.api_url` | `FRONTEND_API_URL` | empty | API origin allowed by CSP; empty falls back to `app.url` |
| `http.throttle.max_attempts` | `5` | Requests per fixed window; required, no code default |
| `http.throttle.window_seconds` | `60` | Window length in seconds; sent as `Retry-After`; required |
| `http.throttle.login_account.max_attempts` | `HTTP_THROTTLE_LOGIN_ACCOUNT_MAX_ATTEMPTS` | `10` | Failed logins per account per window, from any address |
| `http.throttle.login_account.window_seconds` | `900` | Window for the per-account login limit |
| `http.throttle.writes.max_attempts` | `HTTP_THROTTLE_WRITES_MAX_ATTEMPTS` | `60` | Authenticated changes per user per window |
| `http.throttle.writes.window_seconds` | `60` | Window for the per-user write limit |
| `http.throttle.invitations.max_attempts` | `HTTP_THROTTLE_INVITATIONS_MAX_ATTEMPTS` | `10` | Invitation emails per user per window |
| `http.throttle.invitations.window_seconds` | `3600` | Window for the invitation limit |
| `http.throttle.password_reset.max_attempts` | `HTTP_THROTTLE_PASSWORD_RESET_MAX_ATTEMPTS` | `5` | Password reset requests per normalized email per window |
| `http.throttle.password_reset.window_seconds` | `HTTP_THROTTLE_PASSWORD_RESET_WINDOW_SECONDS` | `900` | Window for the per-email reset limit |
| `http.trust_proxy` | `HTTP_TRUST_PROXY` | `false` | Read the client address from `X-Forwarded-For` |
| `http.trusted_proxies` | `HTTP_TRUSTED_PROXIES` | `1` | Proxies in front of the app; the client is this many entries from the right of `X-Forwarded-For` |

CORS origins come from `CORS_ALLOW_ORIGINS`; the other CORS settings are edited in YAML.

## `filesystems.yaml`

| Key | Env | Default | Meaning |
| --- | --- | --- | --- |
| `filesystems.default` | `FILESYSTEM_DISK` | `local` | Disk used when none is named |
| `filesystems.disks.<name>.driver` | - | `local` | `local` or `s3` |
| `filesystems.disks.<name>.root` | - | `storage/app/...` | Root folder, relative to the repository root |
| `filesystems.disks.<name>.url` | - | empty | Public base URL; omit for a private disk |
| `filesystems.disks.<name>.bucket` | `AWS_BUCKET` | empty | S3 bucket name (`s3` only) |
| `filesystems.disks.<name>.region` | `AWS_DEFAULT_REGION` | `us-east-1` | S3 region (`s3` only) |
| `filesystems.disks.<name>.key` | `AWS_ACCESS_KEY_ID` | empty | S3 access key; empty uses the default credential chain |
| `filesystems.disks.<name>.secret` | `AWS_SECRET_ACCESS_KEY` | empty | S3 secret key |
| `filesystems.disks.<name>.endpoint` | `AWS_ENDPOINT` | empty | Custom S3-compatible endpoint |
| `filesystems.disks.<name>.use_path_style_endpoint` | `AWS_USE_PATH_STYLE_ENDPOINT` | `false` | Path-style bucket addressing |

## `logging.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `logging.level` | `LOG_LEVEL` | `INFO` | Standard logging level |
| `logging.json` | `LOG_JSON` | `false` | JSON renderer instead of console |
| `logging.path` | `LOG_PATH` | `storage/logs/ignite.log` | Log file, also written alongside the console; relative to the repository root |

## `mail.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `mail.default` | `MAIL_MAILER` | `resend` | `log` or fallback to Resend |
| `mail.from` | `MAIL_FROM` | `Ignite <noreply@example.com>` | Sender identity |
| `mail.resend.api_key` | `RESEND_API_KEY` | empty | Resend API key |
| `mail.resend.base_url` | `RESEND_BASE_URL` | `https://api.resend.com` | Resend API base URL |

## `models.yaml`

| Key | Default | Description |
| --- | --- | --- |
| `models.default` | `gpt-4o-mini` | Model used when a run omits `model` |
| `models.catalog` | configured chat and embedding models | List of model definitions with provider, capabilities, context window, and optional parameters |
| `models.defaults` | chat and embedding defaults | Optional model IDs keyed by capability |

No environment placeholders are used in this file. Edit it to add models.

## `queue.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `queue.concurrency` | `QUEUE_CONCURRENCY` | `4` | Worker tasks per process |
| `queue.poll_interval` | `QUEUE_POLL_INTERVAL` | `0.5` | Seconds between empty polls |
| `queue.retry_after` | `QUEUE_RETRY_AFTER` | `300` | Seconds before a reservation is stale; keep above every job timeout |
| `queue.gc_every_jobs` | `QUEUE_GC_EVERY_JOBS` | `100` | Jobs between worker GC runs |
| `queue.run_in_web_process` | `QUEUE_WORKERS_IN_WEB` | `false` | Run all configured queues, including `ai`, in the web app lifespan |
| `queue.default_queues` | — | `default`, `mail` | Queues `queue:work` processes without `--queue`; `ai` is excluded on purpose |

## `events.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `events.outbox.grace_seconds` | `EVENTS_OUTBOX_GRACE_SECONDS` | `60` | Age before an undelivered event is relayed |
| `events.outbox.interval_seconds` | `EVENTS_OUTBOX_INTERVAL_SECONDS` | `30` | Seconds between relay passes in the queue worker |
| `events.outbox.batch_size` | - | `100` | Most events delivered per pass |
| `events.outbox.retention_seconds` | `EVENTS_OUTBOX_RETENTION_SECONDS` | `86400` | How long delivered events are kept |

## `observability.yaml`

| Key | Environment variable | Default | Meaning |
| --- | --- | --- | --- |
| `observability.metrics.enabled` | `METRICS_ENABLED` | `false` | Serve Prometheus metrics at `/metrics` |
| `observability.errors.dsn` | `SENTRY_DSN` | empty | Sentry DSN; reporting is off while empty |
| `observability.errors.traces_sample_rate` | `SENTRY_TRACES_SAMPLE_RATE` | `0.0` | Share of transactions sent as traces |
| `observability.tracing.enabled` | `OTEL_ENABLED` | `false` | Export OpenTelemetry spans |
| `observability.tracing.service_name` | `OTEL_SERVICE_NAME` | `ignite` | Service name on spans |
| `observability.tracing.endpoint` | `OTEL_EXPORTER_OTLP_ENDPOINT` | empty | OTLP/HTTP endpoint; SDK default when empty |

## `ai.yaml`

| Key | Environment | Default | Description |
| --- | --- | --- | --- |
| `ai.openai.api_key` | `OPENAI_API_KEY` | empty | OpenAI API key |
| `ai.openai.base_url` | `OPENAI_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible endpoint |
| `ai.openai.allowed_hosts` | `AI_ALLOWED_HOSTS` | `api.openai.com` | Comma-separated exact HTTPS hosts allowed for provider requests |
| `ai.openai.temperature` | `AI_TEMPERATURE` | `0` | Sampling temperature |
| `ai.openai.max_tokens` | `AI_MAX_OUTPUT_TOKENS` | `2048` | Provider-side completion token limit |
| `ai.openai.timeout_seconds` | - | `30` | Timeout for one provider request |
| `ai.openai.max_retries` | - | `1` | Provider retries for transient request failures |
| `ai.openai_compatible.api_key` | `OPENAI_COMPATIBLE_API_KEY` | empty | Credential for a compatible provider |
| `ai.openai_compatible.base_url` | `OPENAI_COMPATIBLE_BASE_URL` | `https://api.openai.com/v1` | Compatible provider endpoint |
| `ai.openai_compatible.allowed_hosts` | `OPENAI_COMPATIBLE_ALLOWED_HOSTS` | empty | Required comma-separated exact HTTPS hosts |
| `ai.openai_compatible.timeout_seconds` | - | `30` | Timeout for compatible-provider requests |
| `ai.openai_compatible.max_retries` | - | `1` | Compatible-provider retries |
| `ai.safety.max_input_chars` | - | `4000` | Maximum accepted prompt size |
| `ai.safety.max_output_chars` | - | `16000` | Maximum accepted model response size |
| `ai.safety.redact_pii` | - | `true` | Redact detected email, phone, SSN and payment-card-like values before storage and provider calls |
| `ai.safety.redact_secrets` | - | `true` | Redact credential-like assignments, bearer tokens and common API-key formats |
| `ai.safety.retention_days` | - | `30` | Delete persisted workflow records older than this age when a new run is reserved |
| `ai.quota.window_seconds` | - | `86400` | Rolling window for the per-user AI allowance |
| `ai.quota.max_runs` | `AI_QUOTA_MAX_RUNS` | `100` | Workflow runs per user per window; `0` is unlimited |
| `ai.quota.max_tokens` | `AI_QUOTA_MAX_TOKENS` | `200000` | Tokens per user per window; `0` is unlimited |

## Environment variable index

```text
APP_NAME APP_ENV APP_DEBUG APP_KEY APP_API_URL APP_WEB_URL ADMIN_NAME ADMIN_EMAIL ADMIN_PASSWORD
AUTH_GUARD AUTH_REGISTRATION JWT_ALGORITHM JWT_TTL JWT_ISSUER
AUTH_PASSWORD_RESET_TTL
CACHE_DRIVER REDIS_URL CACHE_USER_TTL
DB_CONNECTION DB_DRIVER DB_HOST DB_PORT DB_DATABASE DB_USERNAME
DB_PASSWORD DB_POOL_SIZE DB_MAX_OVERFLOW DB_ECHO DB_RATE_LIMIT_POOL_SIZE
EVENTS_OUTBOX_GRACE_SECONDS EVENTS_OUTBOX_INTERVAL_SECONDS EVENTS_OUTBOX_RETENTION_SECONDS
GC_ENABLED GC_FREEZE_ON_START GC_THRESHOLD0 GC_THRESHOLD1 GC_THRESHOLD2
LOG_LEVEL LOG_JSON LOG_PATH
MAIL_MAILER MAIL_FROM RESEND_API_KEY RESEND_BASE_URL
QUEUE_CONCURRENCY QUEUE_POLL_INTERVAL QUEUE_RETRY_AFTER QUEUE_GC_EVERY_JOBS
PROFILING_ENABLED HTTP_TRUST_PROXY HTTP_TRUSTED_PROXIES CORS_ALLOW_ORIGINS
HTTP_THROTTLE_PASSWORD_RESET_MAX_ATTEMPTS HTTP_THROTTLE_PASSWORD_RESET_WINDOW_SECONDS
FRONTEND_ENABLED FRONTEND_PUBLIC_DIR FRONTEND_API_URL
METRICS_ENABLED SENTRY_DSN SENTRY_TRACES_SAMPLE_RATE
OTEL_ENABLED OTEL_SERVICE_NAME OTEL_EXPORTER_OTLP_ENDPOINT
OPENAI_API_KEY OPENAI_BASE_URL AI_ALLOWED_HOSTS AI_TEMPERATURE
AI_MAX_OUTPUT_TOKENS OPENAI_COMPATIBLE_API_KEY
OPENAI_COMPATIBLE_BASE_URL OPENAI_COMPATIBLE_ALLOWED_HOSTS
```

`.env.example` is the canonical local template. The Vite build also reads
`VITE_API_URL` from the root `.env` at build time. Compose additionally
recognises `APP_PORT` and `REDIS_PORT` for published ports.

## Loading and coercion

- Files are loaded in sorted filename order.
- The file stem becomes the top-level key (`queue.yaml` → `queue`).
- A value that is exactly `${VAR}` or `${VAR:-default}` is coerced to
  `bool`, `None`, `int`, `float`, or left as `str`.
- Inline placeholders are substituted as strings.
- `load_config()` is cached per process. Restart to pick up changes.
- `.env` is not loaded with `override=True`, so real process environment
  variables win over the file.
