"""Domain event service provider.

This module implements the domain event service provider.
"""

from dishka import Provider, Scope

from ignite.app.contracts.activity_manager import ActivityManager
from ignite.app.contracts.broadcaster import Broadcaster
from ignite.app.contracts.event_dispatcher import EventDispatcher
from ignite.app.contracts.job_dispatcher import JobDispatcher
from ignite.app.contracts.notifier import Notifier
from ignite.app.contracts.outbox_store import OutboxStore
from ignite.app.contracts.role_repository import RoleRepository
from ignite.app.contracts.thread_repository import ThreadRepository
from ignite.app.contracts.user_repository import UserRepository
from ignite.app.events import (
    ChannelCreated,
    ChannelDeleted,
    ChannelUpdated,
    DeferredEventDispatcher,
    OutboxRelay,
    PasswordChanged,
    PasswordResetRequested,
    PermissionAssigned,
    PermissionCreated,
    PermissionDeleted,
    PermissionUnassigned,
    PermissionUpdated,
    ReplyCreated,
    ReplyDeleted,
    ReplyUpdated,
    RoleAssigned,
    RoleCreated,
    RoleDeleted,
    RoleUnassigned,
    RoleUpdated,
    SyncEventDispatcher,
    ThreadCreated,
    ThreadDeleted,
    ThreadUpdated,
    TicketAssigned,
    TicketCreated,
    TicketMessageCreated,
    TicketUpdated,
    UserAuthenticated,
    UserDeleted,
    UserInvited,
    UserLoggedOut,
    UserRegistered,
    UserUpdated,
)
from ignite.app.listeners import (
    BroadcastChannelEvent,
    BroadcastPermissionEvent,
    BroadcastReplyEvent,
    BroadcastRoleEvent,
    BroadcastThreadEvent,
    BroadcastUserEvent,
    LogChannelEvent,
    LogPermissionEvent,
    LogReplyEvent,
    LogRoleEvent,
    LogThreadEvent,
    LogUserEvent,
    NotifyAccountChange,
    NotifyAssignedAgent,
    NotifyReplyAuthor,
    NotifyRoleChange,
    NotifyTicketRequester,
    RecordUserActivity,
    SendAccountDeletedEmail,
    SendAccountUpdatedEmail,
    SendPasswordResetEmail,
    SendWelcomeEmail,
)
from ignite.app.listeners.request_event_listeners import RequestEventListeners
from ignite.app.listeners.send_invitation_email import SendInvitationEmail
from ignite.app.repositories.outbox import SqlOutboxRepository
from ignite.app.support.repository import Config


class EventServiceProvider(Provider):
    """Wire domain events to their listeners.

    Listeners that need request-scoped dependencies are bound here, and the
    dispatcher map lists the listeners each event triggers.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(SendWelcomeEmail, scope=Scope.REQUEST)
        self.provide(SendAccountUpdatedEmail, scope=Scope.REQUEST)
        self.provide(SendAccountDeletedEmail, scope=Scope.REQUEST)
        self.provide(NotifyAccountChange, scope=Scope.APP)
        self.provide(self.request_event_listeners, scope=Scope.REQUEST)
        self.provide(self.sync_dispatcher, scope=Scope.REQUEST)
        self.provide(
            SqlOutboxRepository,
            scope=Scope.REQUEST,
            provides=OutboxStore,
        )
        self.provide(self.deferred_dispatcher, scope=Scope.REQUEST)
        self.provide(self.outbox_relay, scope=Scope.REQUEST)
        self.provide(self.dispatcher, scope=Scope.REQUEST)

    def request_event_listeners(
        self,
        jobs: JobDispatcher,
        notifier: Notifier,
        threads: ThreadRepository,
        users: UserRepository,
        roles: RoleRepository,
        activities: ActivityManager,
    ) -> RequestEventListeners:
        """Build the request-scoped event listeners.

        Args:
            jobs: Jobs to dispatch.
            notifier: Notifier delivering in-app notifications.
            threads: Thread repository.
            users: User repository.
            roles: Role repository.
            activities: User activity manager.

        Returns:
            The request-scoped event listeners.
        """
        return RequestEventListeners(
            reply_author=NotifyReplyAuthor(jobs, notifier, threads, users),
            role_change=NotifyRoleChange(jobs, notifier, roles, users),
            user_invited=SendInvitationEmail(jobs),
            assigned_agent=NotifyAssignedAgent(jobs, notifier, users),
            ticket_requester=NotifyTicketRequester(jobs, notifier, users),
            password_reset=SendPasswordResetEmail(jobs),
            record_activity=RecordUserActivity(activities),
        )

    def sync_dispatcher(
        self,
        welcome: SendWelcomeEmail,
        updated: SendAccountUpdatedEmail,
        deleted: SendAccountDeletedEmail,
        notify: NotifyAccountChange,
        listeners: RequestEventListeners,
        broadcaster: Broadcaster,
    ) -> SyncEventDispatcher:
        """Provide the dispatcher with the default listener map.

        The stateless log and broadcast listeners are built here
        from the shared broadcaster; stateful listeners that need
        request-scoped dependencies are injected.

        Args:
            welcome: Send welcome email supplied by the caller.
            updated: Send account updated email supplied by the caller.
            deleted: Send account deleted email supplied by the caller.
            notify: Notify account change supplied by the caller.
            listeners: Request-scoped event listeners supplied by the caller.
            broadcaster: Broadcaster supplied by the caller.

        Returns:
            The synchronous dispatcher with the default listener map.
        """
        broadcast_user = BroadcastUserEvent(broadcaster)
        log_user = LogUserEvent()
        broadcast_channel = BroadcastChannelEvent(broadcaster)
        log_channel = LogChannelEvent()
        broadcast_thread = BroadcastThreadEvent(broadcaster)
        log_thread = LogThreadEvent()
        broadcast_reply = BroadcastReplyEvent(broadcaster)
        log_reply = LogReplyEvent()
        broadcast_role = BroadcastRoleEvent(broadcaster)
        log_role = LogRoleEvent()
        broadcast_permission = BroadcastPermissionEvent(broadcaster)
        log_permission = LogPermissionEvent()
        record_activity = listeners.record_activity
        return SyncEventDispatcher(
            {
                UserRegistered: [
                    welcome,
                    notify,
                    broadcast_user,
                    log_user,
                    record_activity,
                ],
                UserInvited: [listeners.user_invited, record_activity],
                UserUpdated: [
                    updated,
                    notify,
                    broadcast_user,
                    log_user,
                    record_activity,
                ],
                UserDeleted: [deleted, notify, broadcast_user, log_user],
                UserAuthenticated: [log_user, record_activity],
                UserLoggedOut: [log_user, record_activity],
                PasswordChanged: [record_activity],
                PasswordResetRequested: [
                    listeners.password_reset,
                    record_activity,
                ],
                ChannelCreated: [broadcast_channel, log_channel],
                ChannelUpdated: [broadcast_channel, log_channel],
                ChannelDeleted: [broadcast_channel, log_channel],
                ThreadCreated: [
                    broadcast_thread,
                    log_thread,
                    listeners.assigned_agent,
                    record_activity,
                ],
                TicketCreated: [record_activity],
                TicketUpdated: [
                    listeners.ticket_requester,
                    record_activity,
                ],
                TicketAssigned: [listeners.assigned_agent, record_activity],
                TicketMessageCreated: [listeners.reply_author, record_activity],
                ThreadUpdated: [broadcast_thread, log_thread],
                ThreadDeleted: [broadcast_thread, log_thread],
                ReplyCreated: [
                    broadcast_reply,
                    log_reply,
                    listeners.reply_author,
                    record_activity,
                ],
                ReplyUpdated: [broadcast_reply, log_reply],
                ReplyDeleted: [broadcast_reply, log_reply],
                RoleCreated: [broadcast_role, log_role],
                RoleUpdated: [broadcast_role, log_role],
                RoleDeleted: [broadcast_role, log_role],
                RoleAssigned: [
                    log_role,
                    listeners.role_change,
                    record_activity,
                ],
                RoleUnassigned: [
                    log_role,
                    listeners.role_change,
                    record_activity,
                ],
                PermissionCreated: [broadcast_permission, log_permission],
                PermissionUpdated: [broadcast_permission, log_permission],
                PermissionDeleted: [broadcast_permission, log_permission],
                PermissionAssigned: [log_permission],
                PermissionUnassigned: [log_permission],
            },
        )

    def deferred_dispatcher(
        self,
        sync: SyncEventDispatcher,
        outbox: OutboxStore,
    ) -> DeferredEventDispatcher:
        """Store events with the request's transaction, then deliver them.

        Args:
            sync: Synchronous dispatcher supplied by the caller.
            outbox: Store the events are written to.

        Returns:
            A deferred dispatcher delivering through ``sync``.
        """
        return DeferredEventDispatcher(sync, outbox)

    def outbox_relay(
        self,
        sync: SyncEventDispatcher,
        outbox: OutboxStore,
        config: Config,
    ) -> OutboxRelay:
        """Build the relay that delivers events no request delivered.

        Args:
            sync: Synchronous dispatcher that runs the listeners.
            outbox: Store holding the events.
            config: Application configuration.

        Returns:
            The outbox relay.
        """
        return OutboxRelay(outbox, sync, config)

    def dispatcher(self, deferred: DeferredEventDispatcher) -> EventDispatcher:
        """Expose the deferred dispatcher through its contract.

        Args:
            deferred: Deferred dispatcher supplied by the caller.

        Returns:
            The deferred dispatcher through its contract.
        """
        return deferred
