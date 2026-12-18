# Events and listeners

Ignite is partially event driven. Services mutate state, dispatch an
immutable domain event, and listeners react. Listeners keep the core
operation small and make side effects replaceable.

## Event base

Events are frozen dataclasses with keyword-only fields:

```python
from dataclasses import dataclass
from ignite.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserRegistered(Event):
    user_id: int
    name: str
    email: str
```

Every event inherits:

| Member | Meaning |
| --- | --- |
| `occurred_at` | UTC timestamp, set at construction |
| `event_name` | The class name, used in logs and broadcasts |

Because events are frozen, a listener cannot mutate the event. Create a
new event or pass data explicitly.

## Built-in events

| Event | Fields | Dispatched by |
| --- | --- | --- |
| `UserRegistered` | `user_id`, `name`, `email` | `UserService.create` |
| `UserUpdated` | `user_id`, `name`, `email` | `UserService.update` |
| `UserDeleted` | `user_id`, `name`, `email` | `UserService.delete` |
| `UserAuthenticated` | `user_id`, `email` | `AuthService.login` |
| `UserLoggedOut` | `user_id`, `email` | `AuthService.logout` |
| `ChannelCreated` / `ChannelUpdated` / `ChannelDeleted` | `channel_id`, `name`, `slug`, `user_id` | `ChannelService.create` / `update` / `delete` |
| `ThreadCreated` / `ThreadUpdated` / `ThreadDeleted` | `thread_id`, `title`, `slug`, `channel_id`, `user_id` (`ThreadCreated` also carries `assigned_to_id`) | `ThreadService.create` / `update` / `delete` |
| `ReplyCreated` / `ReplyUpdated` / `ReplyDeleted` | `reply_id`, `thread_id`, `user_id` | `ReplyService.create` / `update` / `delete` |
| `RoleCreated` / `RoleUpdated` / `RoleDeleted` | `role_id`, `name`, `slug` | `RoleService.create` / `update` / `delete` |
| `RoleAssigned` / `RoleUnassigned` | `user_id`, `role_id` | `RoleService.sync_roles` / `detach_role` |
| `PermissionCreated` / `PermissionUpdated` / `PermissionDeleted` | `permission_id`, `name`, `resource`, `action` | `PermissionService.create` / `update` / `delete` |
| `PermissionAssigned` / `PermissionUnassigned` | `role_id`, `permission_id` | `PermissionService.sync_permissions` / `detach_permission` |

## Dispatcher

`SyncEventDispatcher` is bound to the `EventDispatcher` contract. It
stores an event-type → listener-tuple map and calls each listener in
registration order:

```python
async def dispatch(self, event: Event) -> None:
    for listener in self._listeners.get(type(event), ()):
        try:
            await listener.handle(event)
        except Exception:
            logger.exception("listener_failed", ...)
```

Dispatch is sequential. A listener failure is logged and does not stop the
other listeners. Failures are not retried by the dispatcher.

## Listener map

`EventServiceProvider.dispatcher()` wires the defaults:

| Event | Listeners (in order) |
| --- | --- |
| `UserRegistered` | welcome email, notification, broadcast, log |
| `UserUpdated` | account-updated email, notification, broadcast, log |
| `UserDeleted` | account-deleted email, notification, broadcast, log |
| `UserAuthenticated` | log |
| `UserLoggedOut` | log |
| `ChannelCreated` / `ChannelUpdated` / `ChannelDeleted` | broadcast (`channels`), log |
| `ThreadCreated` | broadcast (`threads`), log, notify and mail the assigned agent (support threads) |
| `ThreadUpdated` / `ThreadDeleted` | broadcast (`threads`), log |
| `ReplyCreated` | broadcast (`replies`), log, notify and mail the thread author |
| `ReplyUpdated` / `ReplyDeleted` | broadcast (`replies`), log |
| `RoleCreated` / `RoleUpdated` / `RoleDeleted` | broadcast (`roles`), log |
| `RoleAssigned` / `RoleUnassigned` | log, notify and mail the user for elevated roles (`admin`, `agent`) |
| `PermissionCreated` / `PermissionUpdated` / `PermissionDeleted` | broadcast (`permissions`), log |
| `PermissionAssigned` / `PermissionUnassigned` | log |

The mail listeners enqueue jobs instead of sending inline. The request
returns before any external delivery happens. Notification and broadcast
listeners call the `Notifier` and `Broadcaster` contracts, which default
to logging transports.

Forum and role resources follow the same shape with log and broadcast
listeners only: their lifecycle events carry no mail or notification
side effects. `RoleAssigned` fires once per role after a sync, and
`RoleUnassigned` fires only when an assignment was actually removed.

Notification listeners send an in-app notification through the `Notifier`
and queue a mail job on the `mail` queue. The mail jobs are
`SendReplyPostedEmailJob`, `SendRoleChangedEmailJob`, and
`SendThreadAssignedEmailJob`. Role change notifications skip the default
`user` role, because registration assigns it through the same events.
`sync_roles` and `sync_permissions` emit one event per change: assignments
for newly added roles or grants, and unassignments for dropped ones.

## Listener shape

A listener implements the `EventListener` protocol:

```python
class SendWelcomeEmail(EventListener):
    def __init__(self, jobs: JobDispatcher) -> None:
        self.jobs = jobs

    async def handle(self, event: Event) -> None:
        if not isinstance(event, UserRegistered):
            return
        await self.jobs.dispatch(
            SendWelcomeEmailJob(name=event.name, email=event.email),
        )
```

A listener registered for several events uses `isinstance` guards to
select the events it cares about. Unknown events are ignored.

Per-resource broadcast and log listeners extend the shared
`BroadcastLifecycleEvent` and `LogLifecycleEvent` bases. A subclass only
declares its channel or log name and the events it relays, so a new
resource needs no duplicated `handle` logic.

Broadcast payloads can carry personal data: `UserRegistered`, `UserUpdated`,
`UserDeleted`, `UserAuthenticated`, and `UserLoggedOut` include an email
address. The bundled log broadcaster records only the event name. A real
transport must not forward those fields to subscribers without redaction.

## Adding a listener

1. Create a class in `app/listeners/` with an async `handle(event)`.
2. Declare dependencies in `__init__` so Dishka can inject them.
3. Register it in `EventServiceProvider` with the appropriate scope.
4. Add it to the relevant list in `dispatcher()`.

Request-scoped listeners (mail jobs) are provided at `Scope.REQUEST`
because they depend on the request-scoped job dispatcher. Stateless
listeners (log, notify, broadcast) are application-scoped.

## Adding an event

1. Create a frozen dataclass in `app/events/`.
2. Export it from `app/events/__init__.py`.
3. Dispatch it from a service using `DispatchesEvents.dispatch()`.
4. Register listeners in `EventServiceProvider`.

```python
class UserService(DispatchesEvents, UserManager):
    async def create(self, *, name, email, password):
        user = await self._persist(User(...))
        await self.dispatch(
            UserRegistered(
                user_id=user.id,
                name=user.name,
                email=user.email,
            ),
        )
        return user
```

`DispatchesEvents` expects the service to have an `events` attribute; the
constructor stores the injected `EventDispatcher` there.

## Timing and transactions

Services persist the record and dispatch the event. Within a request the
dispatcher writes each event to the `outbox_events` table in the request's own
transaction (a transactional outbox), and delivers them in order once that
transaction has committed. Listeners therefore never observe a change that
was rolled back, and a failing request is rolled back with its events: it
sends none.

A request that fails is rolled back, whether it ends in a 4xx domain error or
an unexpected exception. Only rate limit counters survive, because they commit
on their own connection (`DB_RATE_LIMIT_POOL_SIZE`), so failed logins still
count.

Delivery marks the row `delivered_at`. If the process stops between the commit
and the delivery, or a delivery fails, the row stays undelivered and the relay
delivers it later: the queue worker runs a pass every
`events.outbox.interval_seconds`, and `ignite outbox:relay` runs one on demand.
The relay only takes rows older than `events.outbox.grace_seconds`, so it never
races the request that stored them, and it locks rows with `SKIP LOCKED` so
several workers can run it. Delivery is **at least once**: a listener can see
the same event twice, for example if the process stops after the listeners ran
but before the mark was committed. Make listeners safe to repeat. Delivered
rows are deleted after `events.outbox.retention_seconds`.

Events are stored as JSON: every field of an event must be JSON-compatible
(timestamps are converted), and the event class is looked up by name when the
relay rebuilds it.

Listeners that write through the request session (for example, a listener
that enqueues a job) are committed in a second pass after the delivery.

Each listener runs in isolation: an exception is logged as `listener_failed`
and the remaining listeners still run. A listener failure does not fail the
request.

Code that calls a service outside a request scope (a console command or a
test double) dispatches immediately unless it uses the deferred dispatcher.
See [Database](database.md) and
[Known limitations](../reference/limitations.md#events-and-transactions).
