"""Authorization policies.

This module implements the authorization policies.
"""

from ignite.app.policies.channel import ChannelPolicy
from ignite.app.policies.knowledge_base import KnowledgeBasePolicy
from ignite.app.policies.knowledge_source import KnowledgeSourcePolicy
from ignite.app.policies.permission import PermissionPolicy
from ignite.app.policies.reply import ReplyPolicy
from ignite.app.policies.role import RolePolicy
from ignite.app.policies.thread import ThreadPolicy
from ignite.app.policies.ticket import TicketPolicy
from ignite.app.policies.user import UserPolicy
from ignite.app.policies.workflow_run import WorkflowRunPolicy

__all__ = [
    "ChannelPolicy",
    "KnowledgeBasePolicy",
    "KnowledgeSourcePolicy",
    "PermissionPolicy",
    "ReplyPolicy",
    "RolePolicy",
    "ThreadPolicy",
    "TicketPolicy",
    "UserPolicy",
    "WorkflowRunPolicy",
]
