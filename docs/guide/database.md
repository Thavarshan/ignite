# Database

Ignite uses SQLAlchemy 2.0 asynchronously with `psycopg` and Alembic for
schema migrations. The application and worker use the same engine
configuration and model metadata, but each process opens its own engine.

## Engine and session

`DatabaseServiceProvider` creates one application-scoped `AsyncEngine`
from `database.yaml`:

```yaml
default: postgres
echo: false
connections:
  postgres:
    driver: "postgresql+psycopg"
    host: "127.0.0.1"
    port: 5432
    database: ignite
    username: postgres
    password: ""
    pool_size: 10
    max_overflow: 20
```

The engine uses `pool_pre_ping=True`. A request-scoped session is provided
per request (and per job):

```python
async with AsyncSession(engine, expire_on_commit=False) as session:
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
```

This means a successful request commits at the end; writes that joined an
active transaction are committed together. An exception rolls back the
session, including writes staged by repositories.

`build_database_url(connection)` renders a SQLAlchemy URL from a mapping:
driver, username, password, host, port, and database.

## Models

All models inherit the declarative `Base` from `ignite.database` and may
mix in `HasTimestamps`:

```python
class HasTimestamps:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
```

### `users`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `name` | varchar(255) | Required |
| `email` | varchar(255) | Unique index |
| `password` | varchar(255) | bcrypt hash |
| `token_version` | integer | Default `0`; incremented to revoke JWTs |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `channels`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `name` | varchar(255) | Required |
| `slug` | varchar(255) | Unique index; generated automatically |
| `description` | text | Nullable |
| `user_id` | integer | Indexed; cascades on user delete |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `threads`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `channel_id` | integer | Indexed; cascades on channel delete |
| `user_id` | integer | Indexed; cascades on user delete |
| `title` | varchar(255) | Required |
| `slug` | varchar(255) | Unique index; generated automatically |
| `body` | text | Required |
| `assigned_to_id` | integer | Nullable; agent assigned to support threads; indexed |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `tickets`

Support tickets are separate from public forum threads. This single-tenant
domain has no workspace or tenant key; `requester_id` and `assigned_to_id`
scope access through the ticket policy.

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key and current public ticket number |
| `requester_id` | integer | Required; cascades when the requester is deleted |
| `assigned_to_id` | integer | Nullable; set null if an agent is deleted |
| `title` | varchar(255) | Required |
| `category`, `team` | varchar(100) | Nullable queue metadata |
| `source` | varchar(32) | Defaults to `portal` |
| `status`, `priority` | varchar(32) | Lifecycle and queue priority |
| `resolved_at`, `closed_at` | timestamptz | Nullable lifecycle timestamps |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `ticket_conversations` and `ticket_messages`

Every ticket has one private conversation. Messages are public by default;
`is_internal` marks staff-only notes. Author deletion retains the message and
sets `author_id` to null.

| Table | Important columns |
| --- | --- |
| `ticket_conversations` | `id`, unique `ticket_id`, `created_at`, `updated_at` |
| `ticket_messages` | `id`, `conversation_id`, nullable `author_id`, `body`, `is_internal`, timestamps |

### `ticket_status_history`

Each status change records its actor, previous and requested status, optional
internal reason, and creation time. The public history resource deliberately
omits the reason.

### `roles`

### `roles`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `name` | varchar(255) | Required |
| `slug` | varchar(255) | Unique index; generated automatically |
| `description` | text | Nullable |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `role_user`

| Column | Type | Notes |
| --- | --- | --- |
| `user_id` | integer | Part of the primary key; cascades on user delete |
| `role_id` | integer | Part of the primary key; cascades on role delete |

### `permissions`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `name` | varchar(255) | Unique index; `<resource>:<action>`, e.g. `users:read` |
| `resource` | varchar (enum) | One of `users`, `roles`, `permissions`, `channels`, `threads`, `replies`; derived from `name` |
| `action` | varchar(255) | Derived from `name`, e.g. `read` |
| `description` | text | Nullable |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `role_permission`

| Column | Type | Notes |
| --- | --- | --- |
| `role_id` | integer | Part of the primary key; cascades on role delete |
| `permission_id` | integer | Part of the primary key; cascades on permission delete |

### `replies`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | integer | Primary key |
| `thread_id` | integer | Indexed; cascades on thread delete |
| `user_id` | integer | Indexed; cascades on user delete |
| `body` | text | Required |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `jobs`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | uuid | Primary key |
| `queue` | varchar(64) | Indexed |
| `name` | varchar(255) | `module:qualname` |
| `payload` | json | Validated job fields |
| `attempts` | integer | Incremented on reservation |
| `max_attempts` | integer | From `Job.tries` |
| `available_at` | timestamptz | Indexed; reservation gate |
| `reserved_at` | timestamptz | Nullable; stale-reservation gate |
| `reserved_by` | varchar(255) | Worker identifier |
| `timeout` | float | Nullable; per-attempt timeout |
| `backoff` | json | Delay sequence |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `failed_jobs`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | uuid | Primary key |
| `queue` | varchar(64) | Queue name |
| `name` | varchar(255) | Job import path |
| `payload` | json | Job payload |
| `exception` | varchar(255) | Exception class name |
| `message` | text | Exception message |
| `attempts` | integer | Attempts consumed |
| `created_at`, `updated_at` | timestamptz | Server defaults |

### `workflow_runs`

| Column | Type | Notes |
| --- | --- | --- |
| `id` | uuid | Primary key |
| `user_id` | integer | Indexed; no foreign key |
| `status` | varchar(32) | `queued`, `running`, `completed`, `failed` |
| `model` | varchar(255) | Nullable; value supplied at queue time |
| `prompt` | text | Required |
| `response` | text | Nullable |
| `error` | text | Nullable |
| `created_at`, `updated_at` | timestamptz | Server defaults |

`workflow_runs.user_id` is a foreign key with `ON DELETE CASCADE`: deleting a
user also deletes their run history. This is the intended retention policy.

### `rate_limits`

| Column | Type | Notes |
| --- | --- | --- |
| `key` | varchar(255) | Primary key; client + method + path |
| `count` | integer | Fixed-window counter |
| `window_started_at` | timestamptz | Window start |

## Repositories

`Repository[ModelT]` provides generic persistence:

```python
class Repository[ModelT]:
    model: type[ModelT]

    async def find(self, identifier): ...
    async def all(self): ...
    async def first(self): ...
    async def add(self, instance): ...
    async def save(self, instance): ...
    async def delete(self, instance): ...

    @asynccontextmanager
    async def transaction(self): ...
```

Concrete repositories set `model` and add queries:

```python
class SqlUserRepository(Repository[User], UserRepository):
    model = User

    async def find_by_email(self, email: str) -> User | None:
        result = await self.session.scalars(
            select(User).where(User.email == email),
        )
        return result.one_or_none()
```

### Transactions

`transaction()` checks whether the session is already in a transaction:

- if not, it opens one with `session.begin()`;
- if yes, it opens a nested `SAVEPOINT` with `session.begin_nested()`.

`add` and `save` flush and refresh the instance; `delete` flushes without
refreshing. Each helper runs inside `transaction()`: when the session
already has an active transaction (for example after an earlier read), the
write joins it through a `SAVEPOINT` and the request provider commits at
the end. When no transaction is active, the helper starts and commits one
itself. A service may compose several writes atomically:

```python
async with self.transaction():
    await self.save(first)
    await self.save(second)
```

Use `translating_integrity_errors` to map a lost uniqueness race to a
domain error:

```python
async with translating_integrity_errors(
    lambda: EmailAlreadyRegisteredError(user.email),
):
    await repository.save(user)
```

## Migrations

`ignite migrate` builds its Alembic configuration in code, pointing at the
packaged migrations, so it works from an installed wheel. `migrations/env.py`
builds the database URL from the same configuration as the application. The
Alembic CLI (`uv run alembic ...`) reads the repository's `alembic.ini`.

```bash
make migrate            # upgrade to head
make migrate-rollback   # downgrade one revision
make migrate:refresh    # rebuild schema from base (local only, destructive)
make migrate-current    # show current revision
make migrate-history    # show history
make migration NAME="add posts"
```

`migrate:refresh` erases migration-managed data, then reapplies every
migration. It refuses to run outside `APP_ENV=local`; use `make seed` afterward
to repopulate the local demo dataset.

The Docker application container runs `ignite migrate` before starting the
server.

Add a model to the metadata by importing it in `app/models/__init__.py`
and adding its name to the explicit import list in
`database/migrations/env.py`, then autogenerate a revision. Keep each
table in its own ordered revision, as the forum schema does with
`0007_create_channels_table`, `0008_create_threads_table`, and
`0009_create_replies_table`, `0010_create_roles_table`, and
`0011_create_role_user_table`, `0012_create_permissions_table`, and
`0013_create_role_permission_table`, `0014_add_assigned_to_id_to_threads_table`, and `0015_add_user_foreign_key_to_workflow_runs`
adds the nullable `threads.assigned_to_id` column. Review autogenerated migrations; the test
suite builds its schema by applying these migrations, and an integration test
fails when the migrated schema differs from the models.

## Factories and seeders

`Factory` builds and persists model instances with Faker:

```python
class UserFactory(Factory[User]):
    model = User

    def definition(self) -> dict[str, Any]:
        return {
            "name": self.faker.name(),
            "email": f"{uuid4().hex}@example.com",
            "password": self.hasher.hash("password"),
        }
```

| Method | Effect |
| --- | --- |
| `make(**overrides)` | Build an unsaved instance |
| `create(**overrides)` | Add and flush one instance |
| `create_many(count, **overrides)` | Add and flush several |

Seeders implement `async def run()`:

```python
class UserSeeder(Seeder):
    def __init__(self, users: UserFactory) -> None:
        self.users = users

    async def run(self) -> None:
        await self.users.create_many(10)
```

`DatabaseSeeder` runs the RBAC seeder, `DemoDataSeeder`, and the default
`LoadTestSeeder`. The demo seeder creates stable local accounts, role
assignments, channels, threads, replies, safe activity records, and finished AI
workflow history. The load-test seeder ensures there are at least one million
users, one million threads, 25 channels, and 30,000 replies, inserting in
batches. Seed records use stable identifiers so `make seed` can be run
repeatedly; the operation is local-only (`APP_ENV=local`) and can require
substantial time and database storage. Use `make seed-demo` for the small demo
dataset only. The separate `db:seed-load` command remains available for adding
custom-sized load-test fixtures.

## Connection and migration troubleshooting

- Ensure the database in `DB_DATABASE` exists before running migrations.
- Tests create `<database>_test` automatically and need permission to
  connect to the `postgres` maintenance database.
- An unknown `database.default` value produces an obscure failure when
  the engine is created; use a configured connection name.
