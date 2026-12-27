# Ticket endpoints

Tickets are private customer-support records, separate from public forum
channels, threads, and replies. Ignite currently runs as a single-tenant
installation: tickets have no workspace or tenant identifier.

Every endpoint requires a bearer token. Customers can create tickets, see and
reply to their own tickets, and follow status history. Agents can work tickets
that are unassigned or assigned to them; they can claim an unassigned ticket,
change its status and priority, and add private notes. Administrators can
access the entire queue and assign tickets to any agent.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/v1/tickets` | List tickets visible to the caller |
| `POST` | `/v1/tickets` | Create a ticket and its opening message |
| `GET` | `/v1/tickets/{ticket_id}` | Read ticket metadata |
| `PATCH` | `/v1/tickets/{ticket_id}` | Update lifecycle and queue fields |
| `GET` | `/v1/tickets/{ticket_id}/messages` | Read visible conversation entries |
| `POST` | `/v1/tickets/{ticket_id}/messages` | Add a public reply or private note |
| `GET` | `/v1/tickets/{ticket_id}/history` | Read status transitions |

Ticket lists accept `limit` and `offset` (defaults: `100` and `0`), plus
optional `status`, `priority`, and `search` filters. Customers receive only
their own records. Agents receive unassigned tickets and tickets assigned to
them. Administrators and agents with `tickets:assign` can list the full queue.

## Create a ticket

```http
POST /v1/tickets
Content-Type: application/json
```

```json
{
  "title": "Delayed delivery",
  "body": "My order has not arrived.",
  "category": "shipping"
}
```

`title` and `body` are required. `category` is optional. New tickets start
with status `open` and priority `normal`; the opening body is stored as a
customer-visible conversation message.

The response includes `id` and `number` (currently the same unique integer),
requester and assignee references, ticket fields, and timestamps. Conversation
entries are returned only from the messages endpoint.

## Update a ticket

Agents with `tickets:update` and administrators may update `status`,
`priority`, `category`, `team`, or `assigned_to_id`. Agent users may claim
unassigned tickets for themselves. Assigning a ticket to another agent or
clearing an existing assignment requires `tickets:assign` (administrators
bypass this check).

Statuses are `open`, `pending`, `resolved`, and `closed`. Valid transitions:

| Current | Allowed next statuses |
| --- | --- |
| `open` | `pending`, `resolved`, `closed` |
| `pending` | `open`, `resolved`, `closed` |
| `resolved` | `open`, `closed` |
| `closed` | `open` |

Priorities are `low`, `normal`, `high`, and `urgent`. Status changes are
recorded in history with the actor and optional `reason`. Reopening a ticket
clears its resolution and closure timestamps.

## Messages and private notes

```http
POST /v1/tickets/{ticket_id}/messages
Content-Type: application/json
```

```json
{ "body": "I have checked the tracking details." }
```

Messages are public by default. Staff with `ticket_notes:create` may set
`"is_internal": true` to add a private note. Customers never receive private
notes; reading all notes requires `ticket_notes:read`. Public replies require
`tickets:create` for the requester or `tickets:update` for support staff.

The messages endpoint filters private notes in the repository query for
customer requests. The ticket metadata and history resources do not serialize
conversation bodies or internal transition reasons.

## Permissions

The default `user` role has `tickets:read` and `tickets:create`. The `agent`
role has ticket read/update and private-note read/create permissions.
Administrators receive every permission. The policy also checks ticket
ownership, agent role, assignment visibility, and the requested operation;
having a permission alone does not reveal another customer's assigned ticket.

## Errors

| Status | Code | Meaning |
| --- | --- | --- |
| `403` | `forbidden` | The caller cannot access or change this ticket |
| `404` | `ticket_not_found` | No ticket exists with this identifier |
| `422` | `invalid_ticket_transition` | The requested status change is not allowed |
| `422` | `invalid_ticket_assignee` | The selected assignee is not an agent |
| `422` | `validation_error` | Request or query parameters are invalid |
