# Permission endpoints

Permissions grant an action on a resource and are managed under
`/v1/permissions`. Roles accumulate permissions, and users receive
them through their roles. Every permission endpoint requires
authentication, and managing the catalog requires the matching
`permissions:<action>` permission (the seeded administrator holds
them all).

## Resources

A permission always targets one **resource** from this set:

| Resource | Meaning |
| --- | --- |
| `users` | User records |
| `roles` | Roles |
| `permissions` | Permissions |
| `channels` | Forum channels |
| `threads` | Forum threads |
| `replies` | Forum replies |

## Permissions

```http
GET /v1/permissions
GET /v1/permissions/options
POST /v1/permissions
GET /v1/permissions/{permission_id}
PUT /v1/permissions/{permission_id}
DELETE /v1/permissions/{permission_id}
```

`GET /v1/permissions/options` lists the values a name can be built from:

```json
{
  "resources": ["users", "roles", "permissions", "channels", "threads", "replies"],
  "actions": ["read", "create", "update", "delete"]
}
```

Create a permission with a name in `<resource>:<action>` format, built from
those values:

```json
{
  "name": "users:read",
  "description": "Can read users"
}
```

The resource and action are derived from the name and returned as
fields; payloads carrying `resource` or `action` are rejected with
`422`. A name must be exactly one of the listed resources joined to one
of the listed actions by a colon. The actions are `read`, `create`,
`update` (shown as "Edit" in the admin console), and `delete`. Any other
name returns `422 invalid_permission_name`. Duplicate names return `422
permission_name_already_taken`. Renaming a permission re-derives its
resource and action. Deleting a permission removes it from every role.

## Role permissions

```http
GET /v1/roles/{role_id}/permissions
PUT /v1/roles/{role_id}/permissions
DELETE /v1/roles/{role_id}/permissions/{permission_id}
```

Grant permissions to a role with:

```json
{
  "permission_ids": [1, 2]
}
```

`PUT` syncs the grant set: unlisted permissions are revoked, listed
permissions are granted (duplicates grant once), and an empty list
revokes every grant. The response is the role's permission collection
after the sync. `DELETE` revokes one grant and returns `204`;
revoking a permission that is not granted is a no-op.

## User permissions

```http
GET /v1/users/{username}/permissions
```

Lists every permission the user holds through any of their roles,
without duplicates. Like other user records, this is restricted to
the account owner; another user's permissions return `403 forbidden`.

## Errors

| Status | Code |
| --- | --- |
| `401` | `unauthenticated` |
| `403` | `forbidden` |
| `404` | `permission_not_found`, `role_not_found`, `user_not_found` |
| `422` | `validation_error`, `invalid_permission_name`, `permission_name_already_taken` |
