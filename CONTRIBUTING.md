# Contributing

Thank you for contributing.

## Development setup

Install uv, clone the repository, and run:

    uv sync --group dev
    make hooks

## Quality checks

Before submitting a pull request, run:

    make check

`make check` runs every mandatory gate for both the Python API and the
Next.js web app: linting, formatting, docstring and JSDoc coverage, strict
type checks, architecture rules, complexity, dead code, duplication,
dependency hygiene, the Python test suite at 95% branch coverage, and both
builds. Run `make security` for Bandit, ESLint security rules, license policy
`make fix` for safe automatic fixes, and `make ci` for
the complete CI-equivalent gate.

Production docstrings must span multiple lines in Google style
with accurately documented arguments and return values. Keep
comments explanatory: they should say why, not what.

## Pull requests

- Keep changes focused.
- Add tests for new behaviour.
- Update documentation when required.
- Explain the reason for your changes.
