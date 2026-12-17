# Role endpoints

Roles are shared reference data managed under `/v1/roles`. Every role
endpoint requires authentication, and managing roles requires the
matching `roles:<action>` permission. Assignments are restricted to
the account owner (see below).

## Roles

```http
GET /v1/roles
POST /v1/roles
GET /v1/roles/{role_id}
PUT /v1/roles/{role_id}
DELETE /v1/roles/{role_id}
```

Create a role with:

```json
{
  "name": "Editor",
  "description": "Can edit content"
}
```

Role slugs are generated automatically from `name` and kept globally
unique (`editor`, `editor-2`, ...). Renaming a role regenerates its
slug. The request payload rejects `slug` and every other unknown field
with `422`.

A user may belong to many roles, and a role may be assigned to many
users. Deleting a role removes its assignments.

## User roles

```http
GET /v1/users/{username}/roles
PUT /v1/users/{username}/roles
DELETE /v1/users/{username}/roles/{role_id}
```

Assignments belong to the user record. The account owner may list their
own roles. Replacing or removing roles requires the `roles:update`
permission, which only administrators hold, so a user cannot grant
themselves a role through their own account. Other users' roles return
`403 forbidden`.

Replace a user's roles with:

```json
{
  "role_ids": [1, 2]
}
```

`PUT` syncs the assignment set: roles not listed are removed, listed
roles are assigned (duplicates are assigned once), and an empty list
clears every assignment. The response is the user's role collection
after the sync. `DELETE` removes one assignment and returns `204`; removing
a role that is not assigned is a no-op.

## Built-in roles

The seeded `admin`, `agent`, and `user` roles back the `Role` enum used for
registration and authorization. They cannot be deleted or renamed. Their
descriptions can still change.

## Administrator safeguards

The application always keeps at least one administrator. Removing the admin
role from the only administrator, or deleting that account, returns `409`
with code `last_administrator`.

## Errors

| Status | Code |
| --- | --- |
| `401` | `unauthenticated` |
| `403` | `forbidden` |
| `404` | `role_not_found`, `user_not_found` |
| `409` | `built_in_role`, `last_administrator` |
| `422` | `validation_error`, `role_slug_already_taken` |
