"""Model factories.

This module implements the model factories.
"""

from ignite.database.factories.channel import ChannelFactory
from ignite.database.factories.factory import Factory
from ignite.database.factories.permission import PermissionFactory
from ignite.database.factories.reply import ReplyFactory
from ignite.database.factories.role import RoleFactory
from ignite.database.factories.thread import ThreadFactory
from ignite.database.factories.user import UserFactory

__all__ = [
    "ChannelFactory",
    "Factory",
    "PermissionFactory",
    "ReplyFactory",
    "RoleFactory",
    "ThreadFactory",
    "UserFactory",
]
