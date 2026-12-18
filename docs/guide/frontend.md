# Frontend

The `frontend/` directory contains a Next.js 16 application that talks to
the Ignite HTTP API. It uses the **Pages Router**, shadcn/ui components
built on Radix UI, and Tailwind CSS v4.

## Requirements

- Node.js 20.9 or newer
- npm
- A running Ignite API (default `http://127.0.0.1:8000`)

## Run locally

Install the dependencies once, and create the frontend environment file:

```bash
make install
cp frontend/.env.example frontend/.env.local
```

Then start the API and the frontend together:

```bash
make serve
```

The application is available at `http://localhost:3000`.

Configure the API base URL with `NEXT_PUBLIC_API_URL` in
`frontend/.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

The backend CORS defaults allow the local frontend origins, and `CORS_ALLOW_ORIGINS` sets the list, so the
browser can call the API directly during local development.

## Scripts

| Command             | Purpose                                     |
| ------------------- | ------------------------------------------- |
| `npm run dev`       | Start the development server                |
| `npm run build`     | Create a production build                   |
| `npm run start`     | Serve the production build                  |
| `npm run lint`      | Run ESLint                                  |
| `npm run format`    | Format with Prettier                        |
| `npm run typecheck` | Run TypeScript with `--noEmit`              |
| `npm run test`      | Run Vitest (unit and integration projects)  |

Run the checks for both apps from the repository root with `make lint`,
`make types`, `make security`, and the other targets in the testing guide.

## Routes

| Route                   | Access        | Purpose                                        |
| ----------------------- | ------------- | ---------------------------------------------- |
| `/`                     | Public        | Landing page; signed-in users go to dashboard  |
| `/login`                | Guest only    | Sign in (`POST /v1/login`)                     |
| `/register`             | Guest only    | Create an account (`POST /v1/register`)        |
| `/set-password`         | Guest only    | Finish invited account setup                   |
| `/dashboard`            | Authenticated | Channel directory with search                  |
| `/channels/[channelId]` | Authenticated | Threads in a channel; start a thread           |
| `/threads/[threadId]`   | Authenticated | Thread and replies, with inline editing        |
| `/workflows`            | Authenticated | Start an AI workflow run and follow it         |
| `/admin/users`          | `users:read`  | Users, with role assignment                    |
| `/admin/roles`          | `roles:read`  | Roles; create and delete                       |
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

`frontend/src/lib/api/client.ts` is a custom `fetch` wrapper:

- sends and expects JSON;
- injects `Authorization: Bearer <token>` when a token is supplied;
- returns `undefined` for `204 No Content`;
- converts error envelopes into an `ApiError` with `status`, `code`,
  `message`, and optional field `errors`;
- reports an unreachable API as code `network_error`.

Endpoint modules in `frontend/src/lib/api/` wrap the client with typed
payloads:

- `authApi` — register, login, current user, logout;
- `usersApi` — update and delete the authenticated user.

## Session handling

`AuthProvider` in `frontend/src/contexts/auth-context.tsx` owns the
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

All interface elements come from shadcn/ui (`src/components/ui`); pages and
feature components compose them and add no native controls of their own. The
palette is neutral with one indigo accent defined in `src/styles/globals.css`
(`--primary`, `--accent`, `--ring`), for light and dark. Add components with
`npx shadcn@latest add <name>`, then give each function a JSDoc comment and
remove unused exports, which `make docs-check` and `make dead-code` enforce.

Forum conveniences that work on data already loaded: Ctrl/Cmd+K opens the jump
menu (pages, and channels loaded when it opens), the channel thread list can be
searched and sorted, but only for the page shown, and Ctrl/Cmd+Enter posts a
reply.

Shared UI lives in `src/components/common`: `Hint` (tooltip wrapper),
`RelativeTime`, `CopyButton`, `StatCard`, `SearchField` and `PagedSection`.
Press `?` outside a text field to list the keyboard shortcuts; Ctrl/Cmd+K opens
the jump menu. Search on the admin lists filters only the page being shown,
because the lists are paged by the server.

## Security headers

`next.config.ts` sets these on every response, built by
`src/lib/security-headers.ts`:

| Header | Value |
| --- | --- |
| `Content-Security-Policy` | `default-src 'self'`; `connect-src` limited to `'self'` and the origin of `NEXT_PUBLIC_API_URL`; `frame-ancestors 'none'`; `object-src 'none'`; `base-uri` and `form-action` `'self'`; `upgrade-insecure-requests` in production |
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | camera, microphone, geolocation and payment off |
| `Strict-Transport-Security` | two years with subdomains, production only |

`script-src` and `style-src` keep `'unsafe-inline'`, because Next.js emits
inline bootstrap scripts and styles and no nonce pipeline is set up. The dev
server also gets `'unsafe-eval'` and websockets for hot reload. If the browser
should call another origin (an analytics host, a CDN for images), add it to the
matching directive in `security-headers.ts`, or the browser will block it.
`NEXT_PUBLIC_API_URL` is read at build time, so rebuild after changing it.

## Form errors

`frontend/src/lib/form-errors.ts` maps `ApiError` field errors to inputs.
Codes without field errors, such as `email_already_registered`, are
mapped to the relevant field where possible; other failures such as
`too_many_requests` or `network_error` render in a form-level alert.

Client-side validation in `frontend/src/lib/validation.ts` mirrors the
API rules:

| Field    | Rule                                      |
| -------- | ----------------------------------------- |
| Name     | 1–255 characters                          |
| Email    | 3–255 characters, email pattern            |
| Password | 8–255 characters for registration and changes; required for login |

The API remains the source of truth: server validation errors are shown
next to the corresponding fields.
