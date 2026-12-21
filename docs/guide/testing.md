# Testing and quality

Ignite treats tests and static checks as part of the application contract.
The default configuration is strict: 95% branch coverage, 100% docstring
coverage, strict type checking, import boundaries, and complexity limits.

## Test layout

```text
tests/
├── conftest.py          # Application and database fixtures
├── integration/         # HTTP, database, queue, AI, middleware
└── unit/                # Services, helpers, providers, edge cases
```

The suite runs against a real PostgreSQL database. The test database name
is the configured database with a `_test` suffix (`ignite_test` by
default). It is created automatically when missing, the schema is created
from model metadata, and every table is truncated before each test.

The bundled Compose `db` service does not publish port 5432 to the host,
so run the suite against a local PostgreSQL server (or expose the port
yourself) and point `DB_*` at it:

```bash
# Example: a throwaway server that publishes the default port
docker run --rm \
  -e POSTGRES_PASSWORD=postgres \
  -p 5432:5432 postgres:17-alpine
```

The suite creates the `_test` database when it is missing, so the server
only needs a reachable maintenance connection.

## Running tests

```bash
make test                 # Python suite, frontend suites, and end-to-end
make unit-test            # tests/unit and src/ignite/resources/js/tests/unit
make integration-test     # tests/integration and src/ignite/resources/js/tests/integration
make e2e                  # Playwright tests against a freshly seeded database
make coverage             # Python and frontend, both with 95% gates
make test ARGS="-k queue" # pass pytest arguments
```

Pytest configuration:

```toml
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "session"
testpaths = ["tests"]
addopts = [
  "-ra",
  "--strict-markers",
  "--strict-config",
  "--cov=ignite",
  "--cov-branch",
  "--cov-report=term-missing",
  "--cov-report=xml",
  "--cov-fail-under=95",
]
```

`asyncio_mode = "auto"` means `async def` tests run without a marker.
Unknown markers and unknown config keys fail the run.

## Fixtures

`tests/conftest.py` provides:

| Fixture | Scope | Purpose |
| --- | --- | --- |
| `engine` | session | Test database engine and fresh schema |
| `_reset_database` | autouse | Truncate every table before each test |
| `session` | function | Async session bound to the test database |
| `jwt_config` | function | Deterministic JWT settings |
| `application` | function | FastAPI app with a test database provider |
| `client` | function | `httpx.AsyncClient` bound to the app |

The application fixture replaces `DatabaseServiceProvider.engine` with the
shared test engine and closes the container after the test.

## Writing an integration test

```python
import httpx

from tests.integration.helpers import auth_header, register_user


async def test_me_returns_current_user(client: httpx.AsyncClient) -> None:
    body = await register_user(client)

    response = await client.get(
        "/v1/me",
        headers=auth_header(body["token"]),
    )

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"
```

`register_user` posts the standard registration payload and asserts `201`.
The `client` fixture routes requests through the real middleware stack,
error handlers, routes, services, and database.

## Writing a unit test

Use the doubles in `tests/unit/fakes/` for transports and dispatchers:

```python
from tests.unit.fakes import RecordingMailer


async def test_welcome_mail_is_sent() -> None:
    mailer = RecordingMailer()

    await SendWelcomeEmailJob(name="Ada", email="ada@example.com").handle(
        mailer,
    )

    assert mailer.messages[0].to == "ada@example.com"
```

Fakes implement the same protocols as production transports, so they
type-check and stay honest when contracts change.

## Quality gates

Run everything locally:

```bash
make check
```

`make check` runs each target below for both apps. Every row applies the
same standard to Python and TypeScript:

| Target | Python | TypeScript |
| --- | --- | --- |
| `lint` | Ruff lint rules and import ordering | ESLint with strict typescript-eslint rules |
| `format-check` | Ruff formatting | Prettier, 80 columns |
| `docs-check` | Multiline docstrings and Interrogate | JSDoc on exported functions |
| `comments-check` | Ruff `ERA001` | Python comment scanner (`ignite.tooling.comments`) |
| `line-length-check` | 80-column source limit | ESLint `max-len` at 80 columns |
| `syntax-check` | Parse files without importing | TypeScript compiler |
| `types` | Pyright strict | TypeScript strict mode |
| `typecheck` | Mypy strict | TypeScript strict mode |
| `architecture` | Import Linter contracts | ESLint layer rules |
| `complexity` | Xenon | ESLint `complexity` and `max-depth` |
| `dead-code` | Vulture | Knip |
| `duplication` | Pylint duplicate code | jscpd, zero tolerance |
| `deps-check` | Deptry | Knip |
| `coverage` | Pytest, 95% branch coverage | Vitest, 95% lines, branches, functions and statements |
| `build` | Wheel and source distribution | `vite build` |

Security checks are separate:

```bash
make security   # Bandit, ESLint security rules, license policy
make hooks-check
make ci         # check + security + pre-commit hooks
```

CI runs the checks as independent jobs (quality, governance, and
migration checks on Python 3.12; unit and integration tests on 3.12,
3.13, and 3.14), combines coverage from 3.12, and adds migration
validation, lockfile validation, CI workflow policy, a Docker health smoke
test, and a clean-wheel install test. `make ci` runs the same jobs locally,
including the migration check, the lockfile and workflow checks, and the Docker
smoke test, so it needs a running PostgreSQL and Docker.

## Frontend tests

The web app has three layers, all under `src/ignite/resources/js/tests/`:

```text
tests/
├── support/        # MSW server, API URL, fixtures, signed-in session helper
├── unit/           # lib, hooks and the auth context, with no rendering
├── integration/    # components and pages rendered in jsdom, API mocked with MSW
└── e2e/            # Playwright journeys in Chromium against the real API
```

Vitest runs the `unit` and `integration` projects. Coverage is measured over
every file in `src/ignite/resources/js/` (excluding tests and the
`main.tsx` entry point), and the run fails below 95% for lines, branches,
functions, or statements:

```bash
npm run unit-test
npm run integration-test
npm run coverage   # thresholds enforced
```

Integration tests mock the API with MSW. The server rejects unhandled
requests, so a test that calls an endpoint it did not declare fails.

`make e2e` drops and recreates `E2E_DB` (`ignite_e2e` by default), migrates
and seeds it, starts the API with the login rate limit raised through
`HTTP_THROTTLE_MAX_ATTEMPTS`, builds and starts the web app, and runs the
specs. The seeded administrator is `admin@example.com` with the password
`password123`. `make install` downloads Chromium for Playwright; in CI the
job installs it with `--with-deps`.

End-to-end runs use the log mailer (`MAIL_MAILER=log`) with JSON logs. The
invitation spec runs the mail worker itself and reads the link from
`storage/logs/ignite.log`.

## Documentation checks

The Python source requires complete docstrings:

```bash
make docs-check
```

Interrogate fails below 100%. `uv run python -m ignite.tooling
python-standards` also enforces multiline docstrings and the 80-column limit.

The Markdown documentation is built separately:

```bash
make docs-build
```

`zensical build --strict` treats warnings (including broken navigation
targets) as errors.
