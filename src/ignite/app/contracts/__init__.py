"""Shared application contracts.

This module implements the shared application contracts.
"""

from ignite.app.contracts.authenticator import Authenticator
from ignite.app.contracts.broadcaster import Broadcaster
from ignite.app.contracts.cache import Cache
from ignite.app.contracts.channel_manager import ChannelManager
from ignite.app.contracts.channel_repository import ChannelRepository
from ignite.app.contracts.chat_model import ChatModel
from ignite.app.contracts.chat_model_factory import ChatModelFactory
from ignite.app.contracts.event_dispatcher import EventDispatcher
from ignite.app.contracts.hasher import Hasher
from ignite.app.contracts.job_dispatcher import JobDispatcher
from ignite.app.contracts.listener import EventListener
from ignite.app.contracts.mailer import Mailer
from ignite.app.contracts.notifier import Notifier
from ignite.app.contracts.permission_manager import PermissionManager
from ignite.app.contracts.permission_repository import PermissionRepository
from ignite.app.contracts.rate_limit import RateLimiter
from ignite.app.contracts.reply_manager import ReplyManager
from ignite.app.contracts.reply_repository import ReplyRepository
from ignite.app.contracts.role_manager import RoleManager
from ignite.app.contracts.role_repository import RoleRepository
from ignite.app.contracts.thread_manager import ThreadManager
from ignite.app.contracts.thread_repository import ThreadRepository
from ignite.app.contracts.ticket_manager import TicketManager
from ignite.app.contracts.ticket_repository import TicketRepository
from ignite.app.contracts.token_service import TokenService
from ignite.app.contracts.user_manager import UserManager
from ignite.app.contracts.user_repository import UserRepository
from ignite.app.contracts.workflow_manager import WorkflowManager
from ignite.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from ignite.app.contracts.workflow_runner import WorkflowRunner

__all__ = [
    "Authenticator",
    "Broadcaster",
    "Cache",
    "ChannelManager",
    "ChannelRepository",
    "ChatModel",
    "ChatModelFactory",
    "EventDispatcher",
    "EventListener",
    "Hasher",
    "JobDispatcher",
    "Mailer",
    "Notifier",
    "PermissionManager",
    "PermissionRepository",
    "RateLimiter",
    "ReplyManager",
    "ReplyRepository",
    "RoleManager",
    "RoleRepository",
    "ThreadManager",
    "ThreadRepository",
    "TicketManager",
    "TicketRepository",
    "TokenService",
    "UserManager",
    "UserRepository",
    "WorkflowManager",
    "WorkflowRunRepository",
    "WorkflowRunner",
]
