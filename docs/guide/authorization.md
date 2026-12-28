# Authorization

Authorization answers a different question from authentication:
authentication establishes **who** is making the request; authorization
decides **what** that user may do.

Ignite uses Laravel-style policies and an `AuthorizesRequests` concern on
controllers.

## The concern

`Controller` extends `AuthorizesRequests`, which turns a policy decision into
a `403` response:

```python
class AuthorizesRequests:
    def authorize(self, allowed: bool) -> None:
        if not allowed:
            raise ForbiddenError
```

Policies are stateless and bound once in the container
(`PolicyServiceProvider`). A controller action receives the policy it needs as
a parameter, and passes the decision to `authorize` before a mutation or
sensitive read. No policy is looked up by name, so a misspelled action fails
type checking:

```python
class UserController(Controller):
    async def show(
        self,
        user_id: int,
        current: FromDishka[User],
        users: FromDishka[UserManager],
        policy: FromDishka[UserPolicy],
    ) -> UserResource:
        record = await users.get(user_id)
        self.authorize(policy.view(current, record))
        return UserResource.model_validate(record)
```

The first argument is the authenticated user; the second is the record
being accessed. The policy method returns a boolean. A `False` result
raises `ForbiddenError`, which renders as `403` with code `forbidden`.

## UserPolicy

`UserPolicy` gates private user data and mutations with permissions and
ownership:

| Method | Rule |
| --- | --- |
| `view_any(user)` | `users:read` permission |
| `can_list_all(user)` | Administrator role; others receive only their own row |
| `view(user, record)` | `users:read` and ownership |
| `view_profile(user, record)` | Any authenticated caller; only redacted public fields are returned |
| `view_activity(user, record)` | `users:read` and ownership |
| `update(user, record)` | `users:update` and ownership |
| `delete(user, record)` | `users:delete` and ownership |
| `manage_roles(user, record)` | `roles:update` permission |

Administrators bypass the permission and ownership checks. This is why
`GET /v1/users` returns only the current user's record to ordinary users and
why full access to another user's record is denied.

## Forum policies

`SharedRecordPolicy` gives reference data its default rules: each action
requires the matching `<resource>:<action>` permission. `OwnedRecordPolicy`
extends it for user-created records: updating or deleting additionally
requires ownership (`user.id == record.user_id`). `ThreadPolicy` and
`ReplyPolicy` inherit these rules.

`ChannelPolicy` extends `SharedRecordPolicy`: every operation, including
creating, updating, and deleting, requires its matching `channels:<action>`
permission. Administrators retain the shared admin bypass. Support threads
add a visibility rule in `ThreadService` and `ReplyService`: only the creator,
the assigned agent, and administrators may view a thread in the `support`
channel; other users receive `404`.

`TicketPolicy` keeps support tickets separate from forum records. Customers
can read only their own tickets; agents with `tickets:read` can read unassigned
tickets and tickets assigned to themselves. Agents may claim an unassigned
ticket for themselves, while assigning it to another agent or clearing an
existing assignment requires `tickets:assign`. Private notes use separate
`ticket_notes:read` and `ticket_notes:create` permissions and are filtered out
at the repository query for customer reads.

Knowledge-base metadata uses `knowledge_bases:read` and
`knowledge_bases:update`. Registered content and its document history use
`knowledge_sources:read`, `knowledge_sources:create`,
`knowledge_sources:update`, and `knowledge_sources:delete`. Administrators
receive management access; agents can read approved sources by default, while
customer accounts cannot read the knowledge base.
Ignite currently has one application-level knowledge base, not workspace or
tenant-scoped collections. See [Knowledge base endpoints](../api/knowledge.md).

## Role policies

`RolePolicy` treats roles as shared reference data: managing them
requires the matching `roles:<action>` permission. Role assignments are a
property of the user record instead, so `UserRoleController` authorizes
with `UserPolicy`. The account owner may list their own roles. Replacing
or removing them goes through `UserPolicy.manage_roles`, which requires
`roles:update` rather than ownership, so a user cannot grant themselves
a role. Deleting a role removes its assignments from every user.

`PermissionPolicy` treats permissions the same way: managing the shared
permission catalog requires the matching `permissions:<action>`
permission. Grants are authorized
through the record they belong to — `RolePermissionController` uses
`RolePolicy` for a role's grants, and `UserPermissionController` uses
`UserPolicy` so a user can list only their own effective permissions
(the union of grants across their roles). Deleting a permission
revokes it from every role.

## Permission gates

Policy actions generally require the matching permission,
`<resource>:<action>` (for example `threads:update`), held through the user's
roles. The redacted public-profile read is intentionally available to any
authenticated caller. Policy helpers build permission names from the `Resource`
and `PermissionAction` enums, avoiding repeated permission-string formatting.
Checks are deny-by-default: a user with no applicable permission gets
`403 forbidden`. The `admin` role bypasses permission and ownership checks.

List endpoints are gated the same way through each policy's
`view_any` check (the `<resource>:read` permission).

When a token is resolved, the auth service attaches the user's role
slugs and effective permission names to the user record (cached for 60
seconds), so policies stay synchronous and free of database access. Role
changes evict the cache, and so do grant changes on a role: every holder's
cached data is dropped at once.

### Default matrix

`make rbac-seed` (the `ignite rbac:seed` command) seeds this catalog
idempotently, plus a default administrator account. Administrator
credentials come from `auth.admin` configuration
(`ADMIN_NAME`/`ADMIN_EMAIL`/`ADMIN_PASSWORD`). `ADMIN_PASSWORD` is
required outside the `local` environment; in `local` the seeder falls back
to the documented development password `password123`.

| Resource | Admin | Agent | User |
| --- | --- | --- | --- |
| `users` | all | read | read, update, delete |
| `roles` | all | read | read |
| `permissions` | all | read | read |
| `channels` | all | read | read |
| `threads` | all | read, create | read, create, update, delete |
| `replies` | all | read, create | read, create, update, delete |
| `workflows` | all | read, create | read, create |
| `tickets` | all | read, update | read, create |
| `ticket_notes` | all | read, create | — |
| `knowledge_bases` | all | read | — |
| `knowledge_sources` | all | read | — |

The admin role is granted every permission explicitly as well as
bypassing checks, so its effective permission list is complete.
Agents may work the visible support-ticket queue and are also read/create
automation accounts for content generation;
regular users manage their own account and their own forum content.
Users and agents may view their own workflow runs and runs attached to tickets
they can view; administrators may view any run. Ticket-linked creation and
history use `TicketPolicy`, keeping private support conversations separate
from public forum content.
Registration stays public (no `users:create` gate). Workflow runs require
`workflows:read` to list or view an owned run and `workflows:create` to submit
one; creators may cancel their own queued runs. The model catalog remains
authenticated-only.

### Why every user can list roles and permissions

`GET /v1/roles` and `GET /v1/permissions` answer any signed-in user because the
seeded `user` and `agent` roles hold `roles:read` and `permissions:read`. This
is intended: the lists are read-only reference data, they hold no personal
data, and clients use them to render a user's own permissions and role names.
The endpoints are still permission-gated, not open: a role without the grant
gets `403`. To hide the authorization model from regular users, delete those
two grants from the `user` role (`DELETE /v1/roles/{role_id}/permissions/{permission_id}`)
or remove them from `USER_PERMISSIONS` in `database/seeders/rbac.py` before
seeding. Re-running `rbac:seed` adds missing grants, so remove the seeder entry
too or the grant returns.

## WorkflowRunPolicy

`WorkflowRunPolicy` requires the matching workflow permission. Ordinary users
may view only runs they own; administrators bypass both the permission and
ownership checks. Listing uses `workflows:read`, creation uses
`workflows:create`:

```python
def view_any(self, user: User) -> bool:
    return has_permission(user, "workflows:read")


def view(self, user: User, record: WorkflowRunRecord) -> bool:
    return allows_owned_action(
        user, Resource.WORKFLOWS, PermissionAction.READ, record.user_id
    )


def create(self, user: User) -> bool:
    return has_permission(user, "workflows:create")
```

`WorkflowController.show` first loads the run, raising `404` when it does
not exist, then authorizes it, returning `403` for another user's run.

## Adding a policy

1. Create `app/policies/<resource>.py`.

```python
from ignite.app.models.post import Post


class PostPolicy:
    def view(self, user, record: Post) -> bool:
        return record.published or record.author_id == user.id

    def update(self, user, record: Post) -> bool:
        return record.author_id == user.id
```

2. Bind it in the controller that handles the resource.
3. Add a `policy: FromDishka[PostPolicy]` parameter. For a mutation, load the
   record with `for_update=True` and call
   `self.authorize(policy.update(current, record))` before the action runs.
   The lock holds until the request's transaction ends, so the record cannot
   change between the check and the write.
4. Add focused tests for allowed and denied paths.

Policies are plain classes with no dependencies. If a policy needs a
service, inject it into the controller and pass the result to the policy,
or promote the policy to a container-managed object.

## Error behaviour

| Situation | Result |
| --- | --- |
| No token | `401 unauthenticated` |
| Invalid/expired token | `401 unauthenticated` |
| Record missing | `404` (`user_not_found`, `workflow_run_not_found`, `channel_not_found`, `thread_not_found`, `reply_not_found`, `role_not_found`) |
| Record belongs to another user | `403 forbidden` |

The current controllers load the record before authorizing it. A caller
can therefore distinguish "does not exist" (`404`) from "exists but is not
yours" (`403`). This is documented as a known limitation; if resource
existence must not leak, authorize before revealing the lookup result.

## Authorization is not authentication

`AuthController` and `ModelController` inherit the concern but do not bind
a policy, because they never call `authorize`. The concern denies by
default: calling `authorize` without a bound policy, or for an action the
policy does not define, raises `403 forbidden` rather than failing with a
server error. Bind a policy first when adding an authorization check to
those controllers.
