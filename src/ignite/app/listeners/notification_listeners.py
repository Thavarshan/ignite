"""Notification listener bundle.

This module implements the bundle of listeners that notify users about
forum and role activity.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ignite.app.listeners.notify_assigned_agent import NotifyAssignedAgent
    from ignite.app.listeners.notify_reply_author import NotifyReplyAuthor
    from ignite.app.listeners.notify_role_change import NotifyRoleChange
    from ignite.app.listeners.send_invitation_email import SendInvitationEmail
    from ignite.app.listeners.send_password_reset_email import (
        SendPasswordResetEmail,
    )


@dataclass(frozen=True, kw_only=True)
class NotificationListeners:
    """Request-scoped listeners that notify users about activity.

    Attributes:
        reply_author: Notifies thread authors of replies.
        role_change: Notifies users of elevated role changes.
        assigned_agent: Notifies agents of assigned support threads.
        user_invited: Sends the invitation to set a password.
        password_reset: Sends password reset instructions.
    """

    reply_author: NotifyReplyAuthor
    role_change: NotifyRoleChange
    assigned_agent: NotifyAssignedAgent
    user_invited: SendInvitationEmail
    password_reset: SendPasswordResetEmail
