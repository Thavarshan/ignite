"""Request-scoped event listener bundle.

This module groups listeners injected into the domain event dispatcher.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ignite.app.listeners.notify_assigned_agent import NotifyAssignedAgent
    from ignite.app.listeners.notify_reply_author import NotifyReplyAuthor
    from ignite.app.listeners.notify_role_change import NotifyRoleChange
    from ignite.app.listeners.notify_ticket_requester import (
        NotifyTicketRequester,
    )
    from ignite.app.listeners.record_user_activity import RecordUserActivity
    from ignite.app.listeners.send_invitation_email import SendInvitationEmail
    from ignite.app.listeners.send_password_reset_email import (
        SendPasswordResetEmail,
    )


@dataclass(frozen=True, kw_only=True)
class RequestEventListeners:
    """Listeners with request-scoped dependencies used by event dispatch.

    Attributes:
        reply_author: Notifies thread authors of replies.
        role_change: Notifies users of elevated role changes.
        assigned_agent: Notifies agents of assigned support threads.
        ticket_requester: Notifies requesters when ticket status changes.
        user_invited: Sends the invitation to set a password.
        password_reset: Sends password reset instructions.
        record_activity: Persists user activity entries.
    """

    reply_author: NotifyReplyAuthor
    role_change: NotifyRoleChange
    assigned_agent: NotifyAssignedAgent
    ticket_requester: NotifyTicketRequester
    user_invited: SendInvitationEmail
    password_reset: SendPasswordResetEmail
    record_activity: RecordUserActivity
