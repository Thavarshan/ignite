"""Domain events.

This module implements the domain events.
"""

from ignite.app.events.channel_created import ChannelCreated
from ignite.app.events.channel_deleted import ChannelDeleted
from ignite.app.events.channel_updated import ChannelUpdated
from ignite.app.events.deferred_dispatcher import DeferredEventDispatcher
from ignite.app.events.dispatcher import SyncEventDispatcher
from ignite.app.events.event import Event
from ignite.app.events.outbox_relay import OutboxRelay
from ignite.app.events.password_changed import PasswordChanged
from ignite.app.events.password_reset_requested import PasswordResetRequested
from ignite.app.events.permission_assigned import PermissionAssigned
from ignite.app.events.permission_created import PermissionCreated
from ignite.app.events.permission_deleted import PermissionDeleted
from ignite.app.events.permission_unassigned import PermissionUnassigned
from ignite.app.events.permission_updated import PermissionUpdated
from ignite.app.events.reply_created import ReplyCreated
from ignite.app.events.reply_deleted import ReplyDeleted
from ignite.app.events.reply_updated import ReplyUpdated
from ignite.app.events.role_assigned import RoleAssigned
from ignite.app.events.role_created import RoleCreated
from ignite.app.events.role_deleted import RoleDeleted
from ignite.app.events.role_unassigned import RoleUnassigned
from ignite.app.events.role_updated import RoleUpdated
from ignite.app.events.thread_created import ThreadCreated
from ignite.app.events.thread_deleted import ThreadDeleted
from ignite.app.events.thread_updated import ThreadUpdated
from ignite.app.events.ticket_assigned import TicketAssigned
from ignite.app.events.ticket_created import TicketCreated
from ignite.app.events.ticket_message_created import TicketMessageCreated
from ignite.app.events.ticket_updated import TicketUpdated
from ignite.app.events.user_authenticated import UserAuthenticated
from ignite.app.events.user_deleted import UserDeleted
from ignite.app.events.user_invited import UserInvited
from ignite.app.events.user_logged_out import UserLoggedOut
from ignite.app.events.user_registered import UserRegistered
from ignite.app.events.user_updated import UserUpdated

__all__ = [
    "ChannelCreated",
    "ChannelDeleted",
    "ChannelUpdated",
    "DeferredEventDispatcher",
    "Event",
    "OutboxRelay",
    "PasswordChanged",
    "PasswordResetRequested",
    "PermissionAssigned",
    "PermissionCreated",
    "PermissionDeleted",
    "PermissionUnassigned",
    "PermissionUpdated",
    "ReplyCreated",
    "ReplyDeleted",
    "ReplyUpdated",
    "RoleAssigned",
    "RoleCreated",
    "RoleDeleted",
    "RoleUnassigned",
    "RoleUpdated",
    "SyncEventDispatcher",
    "ThreadCreated",
    "ThreadDeleted",
    "ThreadUpdated",
    "TicketAssigned",
    "TicketCreated",
    "TicketMessageCreated",
    "TicketUpdated",
    "UserAuthenticated",
    "UserDeleted",
    "UserInvited",
    "UserLoggedOut",
    "UserRegistered",
    "UserUpdated",
]
