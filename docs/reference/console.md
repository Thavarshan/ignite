# Console commands

The `ignite` command is installed by the package and exposed through
`Makefile` targets. The entry point is `ignite.__main__:main`.

```bash
uv run ignite --help
```

With no subcommand, the CLI prints help and exits successfully.

## Server

```bash
ignite serve [--host HOST] [--port PORT] [--reload]
```

Starts Uvicorn with the `ignite.bootstrap.app:create_app` factory.

| Option | Default | Meaning |
| --- | --- | --- |
| `--host` | `127.0.0.1` | Bind address |
| `--port` | `8000` | Bind port |
| `--reload` | off | Reload on file changes |

```bash
make serve
make serve HOST=0.0.0.0 PORT=8080 RELOAD=1
```

## Queue worker

```bash
ignite queue:work [--queue NAME] [--concurrency N] [--once]
```

| Option | Default | Meaning |
| --- | --- | --- |
| `--queue` | all queues | Drain one queue |
| `--concurrency` | `queue.concurrency` | Worker tasks in this process |
| `--once` | off | Process one job per task, then exit |

```bash
make queue-work
make queue-work ARGS="--once --queue mail --concurrency 8"
```

The worker runs until interrupted. On cancellation, tasks are cancelled
and awaited; in-flight reservations are released when the database
operation completes or become stale after `queue.retry_after`.

## Application information

```bash
ignite about
```

Prints the configured name and environment:

```text
Ignite (local)
```

```bash
make about
```

## Application key

```bash
ignite key:generate
```

Writes a new `APP_KEY=base64:...` value to `.env`. If `.env`
does not exist, it is seeded from `.env.example` when available.

```bash
make key-generate
```

## Migrations

```bash
ignite migrate           # upgrade to head
ignite migrate:rollback  # downgrade one revision
ignite migrate:refresh   # rebuild all migrations (local only, destructive)
```

```bash
make migrate
make migrate-rollback
make migrate:refresh
```

`migrate:refresh` downgrades to Alembic `base` and upgrades to `head`. It
erases all data managed by migrations, refuses to run unless `APP_ENV=local`,
and can be followed by `make seed` to restore the demo dataset.

## AI data retention

```bash
ignite ai:prune
```

Deletes workflow-run records older than `ai.safety.retention_days`. New run
reservations also prune expired records; schedule `ignite ai:prune` at least
daily so expiry is enforced while the application is idle.

The following targets call Alembic directly rather than a `ignite`
subcommand:

```bash
make migrate-current   # uv run alembic current
make migrate-history   # uv run alembic history
make migration NAME="add posts"  # autogenerate a revision
```

Alembic locates `alembic.ini` by searching upward from the working
directory and then from the package location. For an installed wheel,
`alembic.ini` must be present in the working tree or the command fails.

## Seeding

```bash
make seed
```

`db:seed` is local-only (`APP_ENV=local`) and idempotently seeds the built-in
RBAC catalog, configured administrator, a complete demo workspace, and a large
load-test dataset: 1,000,000 users, 25 channels, 1,000,000 threads, and 30,000
replies. The demo workspace includes agent, customer, contributor, and
pending-invitation accounts; discussions with different reply and assignment
states; safe account activity histories; and completed and failed AI run
examples. The high-volume seed is batched but may take several minutes and
requires substantial database storage. Use `make seed-demo` for only the small
demo workspace. The seeder does not manufacture queue or outbox records, though
normal RBAC event listeners may enqueue role-change notifications the first
time it runs.

The configured administrator uses `auth.admin.email` and
`auth.admin.password` (default `admin@example.com` / `password123` locally).
The other active demo accounts use `password123`:
`agent@ignite.test`, `customer@ignite.test`, and
`contributor@ignite.test`. `invited@ignite.test` is deliberately pending
invitation. Load-test accounts use `loadtest-default-*@example.com` and the
password `password123`; `make seed-load-purge` removes load-test accounts and
their related content. Rerunning `make seed` keeps seeded records and does not
duplicate them.

`db:seed-demo` seeds the built-in RBAC catalog, configured administrator, and
small demo workspace without creating load-test records. It is used by the E2E
target to avoid creating millions of records for browser tests.

## Queue inspection

```bash
ignite queue:status
```

Prints:

```text
Pending jobs: 3
Failed jobs: 1
```

```bash
ignite queue:clear
```

Deletes every waiting job and prints the removed count. Failed jobs are
retained.

```bash
make queue-status
make queue-clear
```

## Load-test data

```bash
ignite db:seed-load --users 500 --channels 25 --threads 10000 --replies 30000
ignite db:seed-load --threads 50000 --replies 200000
ignite db:seed-load --purge
```

```bash
make seed-load                       # 500 users, 25 channels, 10,000 threads, 30,000 replies
make seed-load ARGS="--threads 50000 --replies 200000"
make seed-load-purge                 # remove it again
```

`db:seed-load` bulk-inserts data with timestamps spread over the last 90
days, for trying pagination and heavy lists locally. It refuses to run unless
`APP_ENV=local`, needs `make rbac-seed` first so users get the `user` role, and
takes a few seconds. Users are `loadtest-*@example.com` with the password
`password123`, which is also how the purge finds them (their channels, threads
and replies are removed with them).

## Event relay

```bash
ignite outbox:relay
```

Delivers domain events that were stored but never delivered, for example after
an outage, and prints how many. The queue worker already does this on an
interval; events younger than `events.outbox.grace_seconds` are left to the
request that stored them.

## Rate limit reset

```bash
ignite throttle:clear
```

Clears every request rate limit counter, including the login limit, and
prints how many were removed. The counters are stored in the database, not in
the cache, so clearing the cache does not reset them. Use this after locking
yourself out while testing locally.

```bash
make throttle-clear
```

## Command registry

Named commands live in `ignite.routes.console.COMMANDS`:

| Command | Function |
| --- | --- |
| `about` | `about` |
| `key:generate` | `key_generate` |
| `migrate` | `migrate` |
| `migrate:refresh` | `migrate_refresh` |
| `migrate:rollback` | `migrate_rollback` |
| `db:seed` | `seed` |
| `db:seed-demo` | `seed_demo` |
| `queue:status` | `queue_status` |
| `queue:clear` | `queue_clear` |
| `rbac:seed` | `rbac_seed` |
| `throttle:clear` | `throttle_clear` |
| `outbox:relay` | `outbox_relay` |

`serve`, `queue:work`, and `db:seed-load` are special-cased in `__main__.py`
because they take options. To add a command, write a callable in
`routes/console/__init__.py` and add it to the dictionary. A command that
needs async work can follow the `asyncio.run(_command())` pattern used by
seeding and queue inspection.

## Make target map

| Target | Runs |
| --- | --- |
| `make install` | `uv sync --group dev` and `npm ci` |
| `make serve` | API, Vite, default/mail worker, and separate AI worker |
| `make serve-queue` | `uv run ignite queue:work` (default and mail queues) |
| `make serve-ai` | `uv run ignite queue:work --queue ai --concurrency $(AI_QUEUE_CONCURRENCY)` |
| `make about` | `uv run ignite about` |
| `make key-generate` | `uv run ignite key:generate` |
| `make migrate` | `uv run ignite migrate` |
| `make migrate-rollback` | `uv run ignite migrate:rollback` |
| `make migrate:refresh` / `make migrate-refresh` | `uv run ignite migrate:refresh` |
| `make migrate-current` | `uv run alembic current` |
| `make migrate-history` | `uv run alembic history` |
| `make migration` | `uv run alembic revision --autogenerate` |
| `make seed` | `uv run ignite db:seed` (demo plus 1M users and threads) |
| `make seed-demo` | `uv run ignite db:seed-demo` |
| `make queue-work` | `uv run ignite queue:work $(ARGS)` |
| `make queue-status` | `uv run ignite queue:status` |
| `make queue-clear` | `uv run ignite queue:clear` |
| `make seed-load` | `uv run ignite db:seed-load $(ARGS)` |
| `make throttle-clear` | `uv run ignite throttle:clear` |
| `make docs-serve` | `uv run zensical serve` |
| `make docs-build` | `uv run zensical build --strict` |

Run `make` or `make help` for the full annotated list, including quality
and CI targets.
