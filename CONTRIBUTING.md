# Contributing

Thank you for contributing to Ignite — an AI-powered customer support
platform in active development. 🎫

## Before you start

- Read the [product overview](docs/product/overview.md) and
  [roadmap](docs/product/roadmap.md). Ignite distinguishes implemented
  functionality from planned functionality; please do the same in code,
  docs, and pull requests.
- For bugs and feature requests, use the
  [issue templates](.github/ISSUE_TEMPLATE). For vulnerabilities, follow
  [SECURITY.md](SECURITY.md) — never report them in a public issue.

## Development setup

Install [uv](https://docs.astral.sh/uv/), clone the repository, and run:

```bash
make install     # backend (uv) + frontend (npm) dependencies, Playwright browser
make hooks       # install repository pre-commit hooks
cp backend/.env.example backend/.env
make key-generate
make migrate
make rbac-seed
```

Then run the app with `make serve` (API on
`http://127.0.0.1:8000`, frontend on `http://localhost:3000`) and a queue
worker with `make queue-work` in a second terminal. See the
[installation guide](docs/getting-started/installation.md) and the
[README](README.md) for the full walkthrough.

## Quality checks

Before submitting a pull request, run:

```bash
make check
```

`make check` runs every mandatory gate for both the Python API and the
Next.js web app: linting, formatting, docstring and JSDoc coverage,
strict type checks (Pyright, Mypy, TypeScript), architecture rules,
complexity, dead code, duplication, dependency hygiene, the test suites
at the 95% branch-coverage gate, and both builds.

Useful extras:

- `make security` — Bandit, ESLint security rules, and license policy.
- `make audit` — audit locked dependencies against advisory databases.
- `make fix` — apply safe automatic fixes.
- `make ci` — the complete CI-equivalent gate, including the Docker
  smoke test and pre-commit hooks.
- `make docs-build` — build the documentation site in strict mode; a
  broken navigation target fails the build.

Production docstrings must span multiple lines in Google style with
accurately documented arguments and return values. Keep comments
explanatory: they should say why, not what.

## Pull requests

- Keep changes focused — one purpose per pull request, on a dedicated
  branch (not `main`).
- Add tests for new behaviour; do not lower the coverage or typing
  standards.
- Update documentation when behaviour changes, and label planned
  functionality as planned.
- Explain the reason for your changes, using the pull request template.
- Re-exporting or renaming public contracts is a breaking change: call
  it out explicitly and note the migration in `CHANGELOG.md`.
