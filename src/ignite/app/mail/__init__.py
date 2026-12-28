"""Mail delivery.

This module implements the mail delivery.
"""

from ignite.app.mail.account_deleted import AccountDeletedMail
from ignite.app.mail.account_updated import AccountUpdatedMail
from ignite.app.mail.invitation import InvitationMail
from ignite.app.mail.message import MailMessage
from ignite.app.mail.password_reset import PasswordResetMail
from ignite.app.mail.reply_posted import ReplyPostedMail
from ignite.app.mail.role_changed import RoleChangedMail
from ignite.app.mail.thread_assigned import ThreadAssignedMail
from ignite.app.mail.ticket_assigned import TicketAssignedMail
from ignite.app.mail.ticket_reply import TicketReplyMail
from ignite.app.mail.ticket_status_updated import TicketStatusUpdatedMail
from ignite.app.mail.welcome import WelcomeMail

__all__ = [
    "AccountDeletedMail",
    "AccountUpdatedMail",
    "InvitationMail",
    "MailMessage",
    "PasswordResetMail",
    "ReplyPostedMail",
    "RoleChangedMail",
    "ThreadAssignedMail",
    "TicketAssignedMail",
    "TicketReplyMail",
    "TicketStatusUpdatedMail",
    "WelcomeMail",
]
