# Security Policy

## Supported versions

Ignite is alpha software and pre-1.0. Security fixes are applied to the
`main` branch only; there are no supported release branches yet.

| Version | Supported |
| --- | --- |
| `main` (latest) | Yes |
| Older commits / releases | No |

## Reporting a vulnerability

Please **do not** report security vulnerabilities through public issues,
pull requests, or discussions, and do not include exploit details in any
public channel.

Report privately to the repository maintainers through GitHub's private
vulnerability reporting for this repository
(**Security → Advisories → Report a vulnerability**), or contact the
maintainers privately if that channel is unavailable.

A useful report includes:

- the affected component (API, frontend, queue/AI execution, tooling);
- steps to reproduce or a minimal proof of concept;
- the impact you observed, and the Ignite version or commit affected.

Please give maintainers a reasonable opportunity to fix the issue before
disclosing it publicly. Reports made in good faith through this process
will not be treated as violations of project policy.

## Scope notes

- Tokens are signed with `APP_KEY`; a leaked application key or
  `.env` is a credential compromise, not a routine bug — rotate it and
  report privately.
- The queue worker resolves jobs by stored `module:qualname` paths.
  Anyone who can write to the `jobs` table can execute code in the
  worker; protect database access accordingly (see
  [Known limitations](docs/reference/limitations.md)).
- Authentication and authorisation are enforced server-side. Frontend
  permission checks only control what is displayed.
