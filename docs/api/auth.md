# Authentication endpoints

## Register

```http
POST /v1/register
Content-Type: application/json
```

Create a user and issue an access token. Throttled.

### Request body

| Field | Type | Required | Rules |
| --- | --- | --- | --- |
| `name` | string | Yes | 1–255 characters |
| `email` | string | Yes | 3–255 characters, must match the email pattern |
| `password` | string | Yes | 8 characters to 72 bytes (UTF-8) |
| `role` | string | No | One of `admin`, `agent`, `user`; defaults to `user` |

Registration assigns the requested role (the default `user` role is
assigned automatically). Elevated roles (`agent`, `admin`) may only
be assigned by an authenticated administrator: include the admin's
`Authorization: Bearer <token>` header, otherwise the request returns
`403 forbidden`. Unknown role values return `422 validation_error`.
This makes the endpoint reusable for an admin "add user" flow that
creates agent accounts directly.

The email rule is:

```text
^[^@\s]+@[^@\s]+\.[^@\s]+$
```

### Example

```bash
curl -X POST http://127.0.0.1:8000/v1/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"Ada","email":"ada@example.com","password":"password123"}'
```

### Response `201 Created`

```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "name": "Ada",
    "email": "ada@example.com",
    "created_at": "2026-01-01T00:00:00+00:00"
  }
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `token` | string | Signed JWT |
| `token_type` | string | Always `Bearer` |
| `expires_in` | integer | Token lifetime in seconds |
| `user` | object | `UserResource` for the new account |

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `403` | `registration_closed` | Sign-up is closed and the caller is not an administrator |
| `422` | `validation_error` | Missing or invalid field |
| `422` | `email_already_registered` | Email is already in use |
| `429` | `too_many_requests` | Throttle exceeded |
| `406`/`415` | `not_acceptable`/`unsupported_media_type` | Non-JSON negotiation/body |

A duplicate email response:

```json
{
  "code": "email_already_registered",
  "message": "The email ada@example.com is already registered."
}
```

### Side effects

- Hashes the password with bcrypt, which reads at most 72 bytes. Longer
  passwords are rejected with `422` instead of being truncated. Multi-byte
  characters count by their UTF-8 size, so 18 emoji reach the limit.
- Dispatches `UserRegistered`.
- Queues a welcome email, sends a notification, broadcasts on `users`, and
  logs the event, in that order.

## Login

```http
POST /v1/login
Content-Type: application/json
```

Authenticate an existing user and issue a token. Throttled.

### Request body

| Field | Type | Required | Rules |
| --- | --- | --- | --- |
| `email` | string | Yes | 3–255 characters, email pattern |
| `password` | string | Yes | 1 character to 72 bytes (UTF-8) |

### Example

```bash
curl -X POST http://127.0.0.1:8000/v1/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"ada@example.com","password":"password123"}'
```

### Response `200 OK`

Same shape as registration:

```json
{
  "token": "…",
  "token_type": "Bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "name": "Ada",
    "email": "ada@example.com",
    "created_at": "2026-01-01T00:00:00+00:00"
  }
}
```

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `422` | `validation_error` | Missing or invalid field |
| `422` | `invalid_credentials` | Email/password do not match |
| `429` | `too_many_requests` | Throttle exceeded |

```json
{
  "code": "invalid_credentials",
  "message": "These credentials do not match our records.",
  "errors": {
    "email": ["These credentials do not match our records."]
  }
}
```

### Side effects

Dispatches `UserAuthenticated` and logs it.

## Current user

```http
GET /v1/me
Authorization: Bearer <token>
```

Return the user referenced by the token.

### Example

```bash
curl http://127.0.0.1:8000/v1/me \
  -H "Authorization: Bearer $IGNITE_TOKEN"
```

### Response `200 OK`

```json
{
  "id": 1,
  "name": "Ada",
  "email": "ada@example.com",
  "created_at": "2026-01-01T00:00:00+00:00"
}
```

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing, invalid, expired, or revoked token |

## Logout

```http
POST /v1/logout
Authorization: Bearer <token>
```

Revoke every outstanding token for the authenticated user.

### Example

```bash
curl -X POST http://127.0.0.1:8000/v1/logout \
  -H "Authorization: Bearer $IGNITE_TOKEN" -i
```

### Response `204 No Content`

No body.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |

### Side effects

- Increments `users.token_version`.
- Evicts the cached role and permission data.
- Dispatches `UserLoggedOut`.

The token used for the request is rejected on subsequent requests, as are
all other tokens issued before the logout.

## Set a password from an invitation

```http
POST /v1/password/setup
Content-Type: application/json
```

Lets an invited user choose their password. The token comes from the link in
the invitation email. It works once, expires after 72 hours, and is rejected
if the link was never issued, has been used, or has expired.

### Request body

```json
{
  "token": "<token from the invitation link>",
  "password": "a new password"
}
```

`password` must be at least 8 characters and at most 72 bytes in UTF-8.

### Response `204 No Content`

The password is set. The user then signs in with `POST /v1/login`.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `422` | `invalid_setup_token` | The link is unknown, already used, or expired |
| `422` | `validation_error` | The password is too short or too long |
| `429` | `too_many_requests` | Too many requests from one client |

### Side effects

- Clears the setup token so the link cannot be used again.
- Increments `users.token_version`, which signs out any existing sessions.

## Request password reset

```http
POST /v1/password/forgot
Content-Type: application/json
```

Request a password reset email. The same response is returned whether the
address belongs to an active account, an invitation-pending account, or no
account, so the endpoint does not reveal account existence. Eligible reset
emails are queued for delivery.

### Request body

```json
{
  "email": "ada@example.com"
}
```

### Response `202 Accepted`

```json
{
  "message": "If an account exists for that email, password reset instructions will be sent."
}
```

Requests are rate-limited per client address and normalized email. An
additional per-email limit is configured by
`HTTP_THROTTLE_PASSWORD_RESET_MAX_ATTEMPTS` and
`HTTP_THROTTLE_PASSWORD_RESET_WINDOW_SECONDS`.

## Complete password reset

```http
POST /v1/password/reset
Content-Type: application/json
```

Complete a reset using the single-use token from the email link. Reset tokens
are stored as hashes and expire after one hour by default; configure the
lifetime with `AUTH_PASSWORD_RESET_TTL`.

### Request body

```json
{
  "token": "<token from the reset link>",
  "password": "a new password"
}
```

`password` must be at least 8 characters and at most 72 bytes in UTF-8.

### Response `204 No Content`

The password is changed. Sign in with the new password.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `422` | `invalid_password_reset_token` | The link is unknown, already used, or expired |
| `422` | `validation_error` | The password is too short or too long |
| `429` | `too_many_requests` | Too many requests from one client |

### Side effects

- Clears the reset token so the link cannot be used again.
- Increments `users.token_version`, invalidating existing sessions.
- Clears any pending invitation setup token.
