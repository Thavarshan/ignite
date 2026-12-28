# API reference

Ignite exposes a JSON-only HTTP API under `/v1`, plus unversioned health
and documentation endpoints.

- **Base URL:** `http://127.0.0.1:8000`
- **API prefix:** `/v1`
- **Content type:** `application/json` (and `application/*+json`)
- **Authentication:** `Authorization: Bearer <token>`
- **OpenAPI:** `GET /openapi.json`, Swagger UI at `/docs`, ReDoc at
  `/redoc`

## Endpoint summary

| Method | Path | Auth | Throttle | Purpose |
| --- | --- | --- | --- | --- |
| `POST` | `/v1/register` | No | Yes | Create a user and issue a token |
| `POST` | `/v1/login` | No | Yes | Authenticate and issue a token |
| `GET` | `/v1/me` | Yes | No | Read the authenticated user |
| `POST` | `/v1/logout` | Yes | No | Revoke the user's tokens |
| `GET` | `/v1/models` | Yes | No | List the configured model catalog |
| `POST` | `/v1/workflows/runs` | Yes | Yes | Queue an AI workflow run |
| `GET` | `/v1/workflows/runs` | Yes | No | List the caller's runs, newest first |
| `GET` | `/v1/workflows/runs/{run_id}` | Yes | No | Read a run owned by the caller |
| `GET` | `/v1/users` | Yes | No | List the caller's own record |
| `GET` | `/v1/users/{username}` | Yes | No | Read the caller's own record |
| `GET` | `/v1/users/{username}/activity` | Yes | No | Read the caller's activity (or any user's as an administrator) |
| `PUT` | `/v1/users/{username}` | Yes | No | Update the caller's own record |
| `DELETE` | `/v1/users/{username}` | Yes | No | Delete the caller's own record |
| `GET` | `/v1/channels` | Yes | No | List forum channels |
| `POST` | `/v1/channels` | Yes | Yes | Create a forum channel (administrators only) |
| `GET` | `/v1/channels/{channel_id}` | Yes | No | Read a forum channel |
| `PUT` | `/v1/channels/{channel_id}` | Yes | No | Update a channel (administrators only) |
| `DELETE` | `/v1/channels/{channel_id}` | Yes | No | Delete a channel (administrators only) |
| `GET` | `/v1/channels/{channel_id}/threads` | Yes | No | List threads in a channel |
| `POST` | `/v1/channels/{channel_id}/threads` | Yes | Yes | Open a thread |
| `GET` | `/v1/threads/{thread_id}` | Yes | No | Read a thread |
| `PUT` | `/v1/threads/{thread_id}` | Yes | No | Update a thread you opened |
| `DELETE` | `/v1/threads/{thread_id}` | Yes | No | Delete a thread you opened |
| `GET` | `/v1/threads/{thread_id}/replies` | Yes | No | List replies in a thread |
| `POST` | `/v1/threads/{thread_id}/replies` | Yes | Yes | Post a reply |
| `GET` | `/v1/replies/{reply_id}` | Yes | No | Read a reply |
| `PUT` | `/v1/replies/{reply_id}` | Yes | No | Update a reply you posted |
| `DELETE` | `/v1/replies/{reply_id}` | Yes | No | Delete a reply you posted |
| `GET` | `/v1/tickets` | Yes | No | List tickets visible to the caller |
| `POST` | `/v1/tickets` | Yes | Yes | Create a ticket |
| `GET` | `/v1/tickets/{ticket_id}` | Yes | No | Read ticket metadata |
| `PATCH` | `/v1/tickets/{ticket_id}` | Yes | Yes | Update ticket lifecycle and queue fields |
| `GET` | `/v1/tickets/{ticket_id}/messages` | Yes | No | Read visible ticket messages |
| `POST` | `/v1/tickets/{ticket_id}/messages` | Yes | Yes | Reply or add a staff note |
| `GET` | `/v1/tickets/{ticket_id}/history` | Yes | No | Read status history |
| `GET` | `/v1/knowledge/base` | Yes | No | Read application knowledge-base metadata |
| `PUT` | `/v1/knowledge/base` | Yes | Yes | Update knowledge-base metadata |
| `GET` | `/v1/knowledge/sources` | Yes | No | List registered knowledge sources and status |
| `POST` | `/v1/knowledge/sources` | Yes | Yes | Register approved text or URL source |
| `GET` | `/v1/knowledge/sources/{source_id}` | Yes | No | Read source metadata |
| `PUT` | `/v1/knowledge/sources/{source_id}` | Yes | Yes | Update source metadata or content version |
| `GET` | `/v1/knowledge/sources/{source_id}/documents` | Yes | No | Read versioned document provenance |
| `PUT` | `/v1/knowledge/sources/{source_id}/enabled` | Yes | Yes | Enable or disable a source |
| `POST` | `/v1/knowledge/sources/{source_id}/refresh` | Yes | Yes | Mark a source pending for ingestion |
| `DELETE` | `/v1/knowledge/sources/{source_id}` | Yes | Yes | Delete source and its document versions |
| `GET` | `/v1/users/{username}/roles` | Yes | No | List roles assigned to the caller |
| `PUT` | `/v1/users/{username}/roles` | Yes | No | Replace roles assigned to the caller (requires `roles:update`) |
| `DELETE` | `/v1/users/{username}/roles/{role_id}` | Yes | No | Remove one role from the caller (requires `roles:update`) |
| `GET` | `/v1/roles` | Yes | No | List roles |
| `POST` | `/v1/roles` | Yes | Yes | Create a role |
| `GET` | `/v1/roles/{role_id}` | Yes | No | Read a role |
| `PUT` | `/v1/roles/{role_id}` | Yes | No | Update a role |
| `DELETE` | `/v1/roles/{role_id}` | Yes | No | Delete a role |
| `GET` | `/v1/roles/{role_id}/permissions` | Yes | No | List permissions granted to a role |
| `PUT` | `/v1/roles/{role_id}/permissions` | Yes | No | Replace permissions granted to a role |
| `DELETE` | `/v1/roles/{role_id}/permissions/{permission_id}` | Yes | No | Revoke one permission from a role |
| `GET` | `/v1/users/{username}/permissions` | Yes | No | List permissions held through the caller's roles |
| `GET` | `/v1/permissions` | Yes | No | List permissions |
| `POST` | `/v1/permissions` | Yes | Yes | Create a permission |
| `GET` | `/v1/permissions/{permission_id}` | Yes | No | Read a permission |
| `PUT` | `/v1/permissions/{permission_id}` | Yes | No | Update a permission |
| `DELETE` | `/v1/permissions/{permission_id}` | Yes | No | Delete a permission |
| `GET` | `/health` | No | No | Database readiness |
| `GET` | `/up` | No | No | Database readiness |

## Authentication

See [Forum endpoints](forum.md) for the channel, thread, and reply
payloads, slug generation rules, and error codes. See
[Ticket endpoints](tickets.md) for ticket visibility, lifecycle, and private
conversation rules. See
[Role endpoints](roles.md) for role payloads and user role assignments.
See [Permission endpoints](permissions.md) for permission names,
role grants, and a user's effective permissions.
See [Knowledge base endpoints](knowledge.md) for source lifecycle,
permissions, and document provenance.

Protected endpoints require a bearer token obtained from `/v1/register` or
`/v1/login`:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

Missing, malformed, expired, or revoked tokens return `401`:

```json
{
  "code": "unauthenticated",
  "message": "Unauthenticated."
}
```

with `WWW-Authenticate: Bearer`.

Tokens are invalidated for all sessions when the user logs out, changes the
password, or has tokens revoked. See
[Authentication](../guide/authentication.md).

## Request conventions

- Request bodies must be JSON.
- Unknown JSON fields are rejected with `422`.
- Path identifiers are integers for users, forum records, and tickets and UUIDs for
  workflow runs.
- Field names in responses are snake_case.
- Timestamps are ISO 8601 with a timezone offset.

`ForceJsonMiddleware` rejects requests that do not accept JSON with `406`
and bodies without a JSON content type with `415`. It exempts `OPTIONS`
and `/docs`, `/redoc`, and `/openapi.json`.

## Response conventions

Single resources are returned as a bare object. Collections use a `data`
array:

```json
{ "data": [ ... ] }
```

### Pagination

The channel, thread, reply, ticket, role, and permission lists accept `limit` and
`offset` query parameters. `limit` defaults to 100 and must be between 1 and
100; `offset` defaults to 0 and must not be negative. Out-of-range values
return `422`. Without parameters a list returns at most the first 100
records, so ask for later pages explicitly:

```http
GET /v1/channels?limit=25&offset=50
```

Workflow creation returns a run envelope with only `run_id` populated;
the other fields are `null` until the run is read.

## Status codes

| Status | Meaning |
| --- | --- |
| `200` | Successful read or update |
| `201` | User or forum record created |
| `202` | Workflow run accepted for asynchronous execution |
| `204` | Successful delete or logout; no body |
| `401` | Missing/invalid authentication |
| `403` | Authenticated but not authorized |
| `404` | Resource or route not found |
| `406` | Client does not accept JSON |
| `415` | Request body is not JSON |
| `422` | Validation failure or domain rule violation |
| `429` | Throttle limit exceeded |
| `500` | Unexpected server or job error |
| `503` | Health check: database unavailable |

## Throttling

Registration, login, workflow creation, forum record creation, and ticket
creation/messages are throttled per client address, method, and route:

```yaml
throttle:
  max_attempts: 5
  window_seconds: 60
```

Exceeding the limit returns `429` with a `Retry-After` header holding the
window length in seconds. The client address is the socket address unless
`HTTP_TRUST_PROXY=true`, in which case it is the `X-Forwarded-For` entry that
many trusted proxies from the right. Login is also limited per account (10
failed attempts in 15 minutes), and changes to users, roles, permissions,
channels, threads, replies, and tickets are limited per user:

```json
{
  "code": "too_many_requests",
  "message": "Too many attempts. Please try again later."
}
```

There is no `Retry-After` header. The counter is stored in Postgres and is
shared by web processes. Each route has an independent window.

## Errors

All errors use the envelope described in
[Error reference](errors.md):

```json
{
  "code": "forbidden",
  "message": "This action is unauthorized."
}
```

## Versioning

The API version is part of the path (`/v1`). Add a new router under
`routes/api/` and mount it with a new prefix to introduce another version;
do not change the meaning of an existing `/v1` response without a
migration plan.
