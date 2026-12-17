# Ignite frontend

A Next.js 16 application using the Pages Router, shadcn/ui components,
Tailwind CSS v4, and a typed fetch client for the Ignite HTTP API.

## Requirements

- Node.js 20.9 or newer
- npm
- The Ignite API running at `http://127.0.0.1:8000` (or set
  `NEXT_PUBLIC_API_URL`)

## Getting started

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open `http://localhost:3000`.

`NEXT_PUBLIC_API_URL` defaults to `http://127.0.0.1:8000`. Copy
`.env.example` to `.env.local` to point the browser client at another API
host.

## Scripts

| Command             | Purpose                                     |
| ------------------- | ------------------------------------------- |
| `npm run dev`       | Start the development server on port 3000   |
| `npm run build`     | Create a production build                   |
| `npm run start`     | Serve the production build                  |
| `npm run lint`      | Run ESLint                                  |
| `npm run format`    | Format with Prettier                        |
| `npm run typecheck` | Run the TypeScript compiler with `--noEmit` |
| `npm run test`      | Report that no frontend tests exist yet     |

From the repository root, `make lint`, `make types`, `make security` and the
other targets in the testing guide run these same checks for both apps.

## Pages

| Route                   | Access                              | Purpose                                                                          |
| ----------------------- | ----------------------------------- | -------------------------------------------------------------------------------- |
| `/`                     | Public                              | Landing page; signed-in users are sent to `/dashboard`                           |
| `/login`                | Guest only                          | Sign in with email and password (`POST /v1/login`)                               |
| `/register`             | Guest only                          | Create an account (`POST /v1/register`)                                          |
| `/dashboard`            | Signed in                           | Channel directory with search; admins create channels                            |
| `/channels/[channelId]` | Signed in                           | Threads in a channel, paged; start a thread; admins edit or delete the channel   |
| `/threads/[threadId]`   | Signed in                           | Thread, replies, inline reply editing; owners and permitted users edit or delete |
| `/workflows`            | Signed in                           | Start an AI workflow run and follow it to completion                             |
| `/admin/users`          | `users:read`                        | Users, with role assignment                                                      |
| `/admin/roles`          | `roles:read`                        | Roles; create and delete                                                         |
| `/admin/roles/[roleId]` | `roles:read` and `permissions:read` | Choose the permissions a role grants                                             |
| `/admin/permissions`    | `permissions:read`                  | Permissions; create and delete                                                   |
| `/account`              | Signed in                           | Update profile, change password, delete the account                              |
| `/404`                  | Public                              | Not-found fallback                                                               |

Authenticated visitors are redirected away from the login and register
pages. Protected pages redirect unauthenticated visitors to login and
preserve a safe internal `next` destination.

The browser only uses permissions to decide which controls to show. The API
checks every request, so a hidden control is never the only protection.

## Structure

```text
src/
├── components/
│   ├── auth/                   # Auth shell, form field, alert, loader
│   ├── admin/                  # Role, permission and user-role dialogs
│   ├── common/                 # Confirm dialog, pager, load error, access denied
│   ├── forum/                  # Channel and thread dialogs
│   ├── layout/                 # Authenticated app shell
│   └── ui/                     # shadcn/ui primitives
├── contexts/
│   └── auth-context.tsx        # Session state and auth operations
├── hooks/
│   ├── use-redirect-if-authenticated.ts
│   └── use-require-auth.ts
├── lib/
│   ├── api/
│   │   ├── client.ts           # Fetch wrapper and ApiError envelope
│   │   ├── auth.ts             # /v1/register, /v1/login, /v1/me, /v1/logout
│   │   ├── users.ts            # /v1/users/{id} update and delete
│   │   └── types.ts            # API response and payload types
│   ├── form-errors.ts          # Map API errors to field/form messages
│   ├── navigation.ts           # Safe internal redirect validation
│   ├── token-storage.ts        # localStorage token persistence
│   └── validation.ts           # Client-side validation matching the API
├── pages/
│   ├── _app.tsx                # Wraps pages with AuthProvider
│   ├── _document.tsx
│   ├── index.tsx
│   ├── login.tsx
│   ├── register.tsx
│   ├── dashboard.tsx
│   ├── account.tsx
│   └── 404.tsx
└── styles/
    └── globals.css
```

## API client

`src/lib/api/client.ts` wraps `fetch` with:

- JSON `Accept` and `Content-Type` headers;
- optional bearer token injection;
- `204 No Content` handling;
- a typed `ApiError` carrying `status`, `code`, `message`, and field
  `errors`;
- a friendly `network_error` when the API cannot be reached.

The client matches the backend error envelope:

```json
{
  "code": "validation_error",
  "message": "The request payload is invalid.",
  "errors": {
    "email": ["Invalid email address."]
  }
}
```

`AuthProvider` restores a stored token on mount by calling `GET /v1/me`
and clears the local session if the token is rejected. Tokens are kept in
`localStorage` under `ignite.token`. Changing a password revokes existing
tokens, so the account page signs in again with the new password after a
successful update.
