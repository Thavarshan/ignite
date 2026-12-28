"""Queued jobs.

This module implements the queued jobs.
"""

from ignite.app.jobs.job import Job
from ignite.app.jobs.mail_job import MailJob
from ignite.app.jobs.run_workflow import RunWorkflowJob
from ignite.app.jobs.send_account_deleted_email import (
    SendAccountDeletedEmailJob,
)
from ignite.app.jobs.send_account_updated_email import (
    SendAccountUpdatedEmailJob,
)
from ignite.app.jobs.send_password_reset_email import SendPasswordResetEmailJob
from ignite.app.jobs.send_reply_posted_email import SendReplyPostedEmailJob
from ignite.app.jobs.send_role_changed_email import SendRoleChangedEmailJob
from ignite.app.jobs.send_thread_assigned_email import (
    SendThreadAssignedEmailJob,
)
from ignite.app.jobs.send_ticket_assigned_email import (
    SendTicketAssignedEmailJob,
)
from ignite.app.jobs.send_ticket_reply_email import SendTicketReplyEmailJob
from ignite.app.jobs.send_ticket_status_updated_email import (
    SendTicketStatusUpdatedEmailJob,
)
from ignite.app.jobs.send_welcome_email import SendWelcomeEmailJob

__all__ = [
    "Job",
    "MailJob",
    "RunWorkflowJob",
    "SendAccountDeletedEmailJob",
    "SendAccountUpdatedEmailJob",
    "SendPasswordResetEmailJob",
    "SendReplyPostedEmailJob",
    "SendRoleChangedEmailJob",
    "SendThreadAssignedEmailJob",
    "SendTicketAssignedEmailJob",
    "SendTicketReplyEmailJob",
    "SendTicketStatusUpdatedEmailJob",
    "SendWelcomeEmailJob",
]
