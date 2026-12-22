# User endpoints

All user endpoints require authentication and operate on the caller's own
record. Users are addressed by their username, never by numeric ID. The path
identifier exists for REST shape, but the policy rejects access to another
user's record.

## User resource

```json
{
  "id": 1,
  "name": "Ada",
  "username": "ada",
  "email": "ada@example.com",
  "created_at": "2026-01-01T00:00:00+00:00"
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | integer | User identifier |
| `name` | string | Display name |
| `username` | string | Unique, generated from the name at registration (for example `ada-lovelace`). It never changes. |
| `email` | string | Email address |
| `created_at` | string | ISO 8601 timestamp |

The password hash and `token_version` are never serialized.

## List users

```http
GET /v1/users?limit=20&offset=0
Authorization: Bearer <token>
```

Administrators receive one page of every account, ordered by identifier.
Other callers receive only their own record, so email addresses of other
accounts are never listed.

### Query parameters

| Parameter | Type | Meaning |
| --- | --- | --- |
| `limit` | integer | Maximum number of users to return |
| `offset` | integer | Number of users to skip (administrators only) |

### Response `200 OK`

```json
{
  "data": [
    {
      "id": 1,
      "name": "Ada",
      "username": "ada",
      "email": "ada@example.com",
      "created_at": "2026-01-01T00:00:00+00:00"
    }
  ]
}
```

### Errors

| Status | Code |
| --- | --- |
| `401` | `unauthenticated` |

## Add a user

```http
POST /v1/users
Authorization: Bearer <token>
Content-Type: application/json
```

Requires the `users:create` permission. Administrators use this endpoint to
add an account. The account has no usable password until its owner follows
the invitation link, so the response carries no token and the new user cannot
sign in yet.

### Request body

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `name` | string | yes | 1 to 255 characters |
| `email` | string | yes | Must be unique |
| `role` | string | no | Defaults to `user`; `agent` and `admin` must exist |

### Response `201 Created`

The created user, in the same shape as the list response.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `403` | `forbidden` | The caller lacks `users:create` |
| `422` | `validation_error` | Invalid body, or the email is already registered |

### Side effects

- Creates the user with the requested role.
- Marks the invitation as pending.
- Dispatches `UserInvited`, which queues `SendInvitationEmailJob`. The job issues
  a single-use setup token that expires after 72 hours when it sends the email.

## Resend an invitation

```http
POST /v1/users/{username}/invitation
Authorization: Bearer <token>
```

Requires the `users:create` permission. Sends a fresh invitation to a user
who has not set a password yet. The previous link stops working at once.

Resending is refused once the user has set a password, so it cannot be used to
reset someone else's password.

### Response `204 No Content`

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `403` | `forbidden` | The caller lacks `users:create` |
| `404` | `not_found` | No user has this username |
| `422` | `invitation_not_pending` | The user already set a password |

### Side effects

- Dispatches `UserInvited`, which queues a new invitation email. The new link is
  issued when the job runs, and it replaces the previous one.

## Show a user

```http
GET /v1/users/{username}
Authorization: Bearer <token>
```

### Path parameters

| Parameter | Type | Meaning |
| --- | --- | --- |
| `username` | string | Username of the user |

### Response `200 OK`

A `UserResource` when the caller is the user or an administrator. For any
other signed-in caller, a public profile with only `name`, `username`, and
`created_at`, so email addresses are not exposed.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `404` | `user_not_found` | No user with that username |

```json
{
  "code": "user_not_found",
  "message": "User ada-lovelace not found."
}
```

## Update a user

```http
PUT /v1/users/{username}
Authorization: Bearer <token>
Content-Type: application/json
```

### Request body

All fields are optional; omitted fields keep their current value.

| Field | Type | Rules |
| --- | --- | --- |
| `name` | string or null | 1–255 characters |
| `email` | string or null | 3–255 characters, email pattern |
| `password` | string or null | 8 characters to 72 bytes (UTF-8) |

An empty object `{}` is valid. It still persists the record and dispatches
`UserUpdated`, which queues an account-updated email, sends a
notification, broadcasts, and logs.

### Example

```bash
curl -X PUT http://127.0.0.1:8000/v1/users/ada-lovelace \
  -H "Authorization: Bearer $IGNITE_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name":"Ada Lovelace"}'
```

### Response `200 OK`

The updated `UserResource`.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `404` | `user_not_found` | No user with that username |
| `403` | `forbidden` | The record belongs to another user |
| `422` | `validation_error` | Invalid field |
| `422` | `email_already_registered` | Email belongs to another account |

### Password changes

Changing the password:

- hashes the new value with bcrypt;
- increments `token_version`;
- evicts the cached user;
- invalidates every token issued before the change.

The response succeeds, but the token used for the update no longer works.
Log in with the new password to obtain a fresh token.

## View a user's activity

```http
GET /v1/users/{username}/activity?limit=20&offset=0
Authorization: Bearer <token>
```

The profile owner and administrators can read this durable, newest-first
timeline. Other signed-in members receive `403`, even when their role has
`users:read` for its existing owner-scoped user operations.

### Response `200 OK`

```json
{
  "data": [
    {
      "id": 42,
      "action": "security.password_changed",
      "details": {"method": "password_reset"},
      "occurred_at": "2026-12-22T17:20:00Z",
      "actor_name": "Ada Lovelace"
    }
  ],
  "total": 42
}
```

The profile UI groups entries by date. The first version records account
creation/invitations and updates, successful sign-ins and sign-outs, password
reset requests and changes, role assignments/removals, and thread/reply
creation. Passwords, reset tokens, email values, and reply bodies are never
included in the activity details. Entries are written from the transactional
event outbox and retained independently of its short delivery-retention window.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `403` | `forbidden` | Caller is neither the profile owner nor an administrator |
| `404` | `user_not_found` | No user with that username |
| `422` | `validation_error` | Invalid pagination parameter |

## Delete a user

```http
DELETE /v1/users/{username}
Authorization: Bearer <token>
```

### Response `204 No Content`

No body.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing or invalid token |
| `404` | `user_not_found` | No user with that username |
| `403` | `forbidden` | The record belongs to another user |

### Side effects

- Deletes the user row.
- Evicts the cached role and permission data.
- Dispatches `UserDeleted`, which queues the account-deleted email, sends
  a notification, broadcasts, and logs.
- Outstanding tokens stop resolving and return `401`.
- Workflow runs owned by the user are **not** deleted; there is no foreign
  key or cascade.

## Authorization order

The controller loads the record first, then authorizes:

1. missing record → `404`;
2. record owned by another user → `403`;
3. otherwise, perform the operation.

This lets a caller distinguish a missing id from an id they do not own.
If that distinction is sensitive, change the controller to authorize
without revealing which case occurred.
