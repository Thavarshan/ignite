# Conversation endpoints

Channels, threads, and replies remain available as the public forum API.
Support tickets are a distinct private domain with their own lifecycle and
conversation endpoints; see [Ticket endpoints](tickets.md). The reserved
`support` channel remains available for compatibility with existing clients.

Channels and threads are addressed by their slugs, such as
`/v1/channels/general` and `/v1/threads/hello-world`. Replies are addressed by
identifier. Threads and replies name their author:

```json
{
  "id": 12,
  "channel_slug": "general",
  "author": {"id": 3, "name": "Ada"},
  "assigned_to": null
}
```

`author` and `assigned_to` carry the user's identifier and display name, so
clients can show names without a second request. `assigned_to` is `null` when
no agent is assigned.

Conversation resources are available under `/v1/channels`, `/v1/threads`,
and `/v1/replies`. Every conversation endpoint requires authentication.
Only the
creator of a thread, and only the author of a reply, may update or delete
it; other authenticated users receive `403 forbidden`.

Channel operations require their matching `channels:<action>` permission.
Any authenticated user with `channels:read` may list and read them.
Administrators bypass the permission checks; other users need an explicit
grant for each write action and receive `403 forbidden` without it.

## Channels

```http
GET /v1/channels
POST /v1/channels
GET /v1/channels/{channel_slug}
PUT /v1/channels/{channel_slug}
DELETE /v1/channels/{channel_slug}
```

Create a channel with:

```json
{
  "name": "General",
  "description": "General discussion"
}
```

Channel slugs are generated automatically from `name` and kept globally
unique (`general`, `general-2`, ...). Renaming a channel regenerates its
slug, except for the reserved `support` channel, whose slug is locked. The
request payload rejects `slug` and every other unknown field with
`422`.

## Threads

```http
GET /v1/channels/{channel_slug}/threads
POST /v1/channels/{channel_slug}/threads
GET /v1/threads/{thread_slug}
PUT /v1/threads/{thread_slug}
DELETE /v1/threads/{thread_slug}
```

Create a thread with:

```json
{
  "title": "Hello world",
  "body": "Opening post"
}
```

Threads require an existing channel (`404 channel_not_found`). Thread slugs
are generated automatically from `title` and kept globally unique;
changing the title regenerates the slug.

### Support channel

The reserved `support` channel is a load-balanced support queue. Each new
thread in it is assigned to the agent with the fewest assigned support
threads (ties go to the lowest user id), and the response exposes the agent
as `assigned_to`. When no agent exists, the thread is left unassigned.

Support threads and their replies are visible only to the user who opened
the thread, its assigned agent, and administrators. Anyone else receives
`404 thread_not_found`, so the existence of a support thread is not revealed.

## Replies

```http
GET /v1/threads/{thread_slug}/replies
POST /v1/threads/{thread_slug}/replies
GET /v1/replies/{reply_id}
PUT /v1/replies/{reply_id}
DELETE /v1/replies/{reply_id}
```

Create a reply with:

```json
{
  "body": "First reply"
}
```

Replies require an existing thread (`404 thread_not_found`) and have no
slug.

## Errors

| Status | Code |
| --- | --- |
| `401` | `unauthenticated` |
| `403` | `forbidden` |
| `404` | `channel_not_found`, `thread_not_found`, `reply_not_found` |
| `422` | `validation_error`, `channel_slug_already_taken`, `thread_slug_already_taken` |
