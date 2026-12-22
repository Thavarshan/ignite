# Frontend

The frontend source lives in `src/ignite/resources/js` and is a Vite + React
19 single-page application that talks to the Ignite HTTP API. It uses local
router and head helpers, shadcn/ui components built on Radix UI, and Tailwind
CSS v4, with shared styles in `src/ignite/resources/css/globals.css`. Vite
writes the production build to the root `public` directory.

## Requirements

- Node.js 20.9 or newer
- npm
- A running Ignite API (default `http://127.0.0.1:8000`)

## Run locally

Install dependencies once from the repository root:

```bash
make install
cp .env.example .env
```

Then start both processes together:

```bash
make serve
```

The API listens on `http://127.0.0.1:8000` and the Vite development server
listens on `http://localhost:3000`. `make serve` also starts workers for the
`default`, `mail`, and `ai` queues. The AI worker runs separately so long AI
jobs do not block mail delivery. Set `AI_QUEUE_CONCURRENCY` to change its
concurrency (default `2`). Use `make serve-api`, `make serve-web`,
`make serve-queue`, or `make serve-ai` to run individual processes.

The frontend reads `VITE_API_URL` at build time (Vite loads the root `.env`,
and Docker accepts it as a build argument); when unset, the development
server calls `http://127.0.0.1:8000` and production builds use same-origin
requests. Set it in the root `.env` when the API lives at another origin:

```bash
VITE_API_URL=http://127.0.0.1:8000
```

The backend CORS defaults allow the local frontend origins, and
`CORS_ALLOW_ORIGINS` sets the list, so the browser can call the API directly
during local development.

## Scripts

Run these from the repository root:

| Command                 | Purpose                                           |
| ----------------------- | ------------------------------------------------- |
| `npm run dev`           | Start the Vite development server on port 3000    |
| `npm run build`         | Build the production SPA into `public`            |
| `npm run start`         | Preview the production build on port 3000         |
| `npm run lint`          | Run ESLint                                        |
| `npm run format`        | Format with Prettier                              |
| `npm run format-check`  | Check formatting with Prettier                    |
| `npm run typecheck`     | Run TypeScript with `--noEmit`                    |
| `npm run test`          | Run Vitest unit and integration projects          |
| `npm run unit-test`     | Run Vitest unit project                           |
| `npm run integration-test` | Run Vitest integration project                 |
| `npm run coverage`      | Run Vitest with the 95% coverage thresholds       |

`make lint`, `make types`, `make security`, and the other Make targets run
the same checks together with the Python gates.

## Serving the built SPA

FastAPI serves the built SPA for browser page routes, serves hashed files
under `/assets`, and keeps API, health, metrics, documentation, and storage
paths ahead of the SPA catch-all. In production it enables the build
automatically when `public/index.html` exists. Override that with the
frontend settings in `.env`:

| Variable | Purpose |
| --- | --- |
| `FRONTEND_ENABLED` | `true`/`false`; empty auto-enables in production when the build exists |
| `FRONTEND_PUBLIC_DIR` | Alternate built directory; relative paths resolve from the repository root |
| `FRONTEND_API_URL` | API origin allowed by CSP; empty falls back to `APP_API_URL` |

`src/ignite/app/http/frontend.py` resolves these settings and rejects path
traversal, NUL bytes, and API or asset paths when serving the SPA index.

## Routes

| Route                   | Access        | Purpose                                        |
| ----------------------- | ------------- | ---------------------------------------------- |
| `/`                     | Public        | Landing page; signed-in users go to dashboard  |
| `/login`                | Guest only    | Sign in (`POST /v1/login`)                     |
| `/register`             | Guest only    | Create an account (`POST /v1/register`)        |
| `/forgot-password`      | Public        | Request a password reset email                  |
| `/reset-password`       | Reset link    | Choose a new password from a reset email       |
| `/set-password`         | Invitation    | Finish invited account setup                   |
| `/dashboard`            | Authenticated | Channel directory with search; admins create channels |
| `/channels/[slug]`      | Authenticated | Threads in a channel; start a thread           |
| `/threads/[slug]`       | Authenticated | Thread and replies, with inline editing        |
| `/users/[username]`     | Authenticated | Member profile (name, username, join date)     |
| `/workflows`            | Authenticated | Start an AI workflow run and follow it         |
| `/admin/users`          | `users:read`  | Users, with role assignment                    |
| `/admin/roles`          | `roles:read`  | Roles; create and delete                       |
| `/admin/roles/[roleId]` | `roles:read` and `permissions:read` | Choose permissions for a role |
| `/admin/permissions`    | `permissions:read` | Permissions; create and delete            |
| `/account`              | Authenticated | Profile, password change, account deletion     |
| `/404`                  | Public        | Not-found fallback                             |

The channel and thread pages are today's conversation experience. A
ticket-oriented interface is planned; see the
[roadmap](../product/roadmap.md).

Protected pages redirect unauthenticated visitors to `/login` with a
`next` query parameter. Login and registration redirect authenticated
visitors to `/dashboard`, or to a validated internal `next` path.

## API client

`src/ignite/resources/js/lib/api/client.ts` is a custom `fetch` wrapper:

- sends and expects JSON;
- injects `Authorization: Bearer <token>` when a token is supplied;
- returns `undefined` for `204 No Content`;
- converts error envelopes into an `ApiError` with `status`, `code`,
  `message`, and optional field `errors`;
- reports an unreachable API as code `network_error`.

Endpoint modules in `src/ignite/resources/js/lib/api/` wrap the client with
typed payloads for auth and account setup, channels, threads, replies, roles,
permissions, users, and AI workflows.

## Session handling

`AuthProvider` in `src/ignite/resources/js/contexts/auth-context.tsx` owns the
session:

1. On mount it reads `ignite.token` from `localStorage`.
2. If present, it calls `GET /v1/me` to validate the token and load the
   user.
3. Invalid tokens are removed and the visitor becomes unauthenticated.
4. Login and registration store the returned token and user.
5. Logout calls `POST /v1/logout` and clears the local session even if the
   request fails.
6. Updating the user's password revokes the current token on the server,
   so the frontend immediately signs in again with the new password to
   keep the current session active.
7. Deleting the account clears the local session after the API succeeds.

Tokens are kept in `localStorage`. This is a recorded decision, not an
oversight: it keeps the API stateless and avoids CSRF handling, at the price
that script running on the page can read the token. The mitigations are the
security headers below and the absence of `dangerouslySetInnerHTML`. A move to
an HTTP-only, `SameSite` cookie (with CSRF protection) or a backend-for-frontend
session layer is deferred until the authentication service work settles; do it
before handling data that is more sensitive than support conversations.

## Interface

All interface elements come from shadcn/ui
(`src/ignite/resources/js/components/ui`); pages and feature components
compose them and add no native controls of their own. The palette is neutral
with one indigo accent defined in `src/ignite/resources/css/globals.css`
(`--primary`, `--accent`, `--ring`), for light and dark. Add components with
`npx shadcn@latest add <name>`, then give each function a JSDoc comment and
remove unused exports, which `make docs-check` and `make dead-code` enforce.

Forum conveniences that work on data already loaded: Ctrl/Cmd+K opens the jump
menu (pages, and channels loaded when it opens), the channel thread list can be
searched and sorted, but only for the page shown, and Ctrl/Cmd+Enter posts a
reply.

Shared UI lives in `src/ignite/resources/js/components/common`: `Hint`
(tooltip wrapper), `RelativeTime`, `CopyButton`, `StatCard`, `SearchField`
and `PagedSection`. Press `?` outside a text field to list the keyboard
shortcuts; Ctrl/Cmd+K opens the jump menu. Search on the admin lists filters
only the page being shown, because the lists are paged by the server.

## Security headers

`SecurityHeadersMiddleware` in
`src/ignite/app/http/middleware/security.py` adds these headers to every
response produced by FastAPI:

| Header | Value |
| --- | --- |
| `Content-Security-Policy` | `default-src 'self'`; `connect-src` limited to `'self'` and the origin of `FRONTEND_API_URL` (falling back to `APP_API_URL`); `frame-ancestors 'none'`; `object-src 'none'`; `base-uri` and `form-action` `'self'`; `upgrade-insecure-requests` in production |
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | camera, microphone, geolocation and payment off |
| `Strict-Transport-Security` | two years with subdomains, production only |

`script-src` and `style-src` keep `'unsafe-inline'`, because the SPA shell
and component libraries use inline styles and no nonce pipeline is set up.
Development adds `'unsafe-eval'` and websockets for hot reload.
`vite.config.ts` applies the same headers to the Vite dev and preview servers
using `VITE_API_URL` or `http://127.0.0.1:8000`, so local previews match
FastAPI. If the browser should call another origin (an analytics host, a CDN
for images), add it to the matching directive in `security.py` and mirror it in
`src/ignite/resources/js/lib/security-headers.ts`, or the browser will block
it. `VITE_API_URL` is embedded at build time, so rebuild after changing it.

## Form errors

`src/ignite/resources/js/lib/form-errors.ts` maps `ApiError` field errors to
inputs. Codes without field errors, such as `email_already_registered`, are
mapped to the relevant field where possible; other failures such as
`too_many_requests` or `network_error` render in a form-level alert.

Client-side validation in `src/ignite/resources/js/lib/validation.ts` mirrors
the API rules:

| Field    | Rule                                      |
| -------- | ----------------------------------------- |
| Name     | 1–255 characters                          |
| Email    | 3–255 characters, email pattern            |
| Password | 8–255 characters for registration and changes; required for login |

The API remains the source of truth: server validation errors are shown
next to the corresponding fields.
