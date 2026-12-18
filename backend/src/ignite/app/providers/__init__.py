"""Service providers.

This module implements the service providers.
"""

from ignite.app.providers.ai import AiServiceProvider
from ignite.app.providers.app import AppServiceProvider
from ignite.app.providers.auth import AuthServiceProvider
from ignite.app.providers.broadcasting import BroadcastingServiceProvider
from ignite.app.providers.cache import CacheServiceProvider
from ignite.app.providers.database import DatabaseServiceProvider
from ignite.app.providers.events import EventServiceProvider
from ignite.app.providers.filesystem import FilesystemServiceProvider
from ignite.app.providers.logging import LoggingServiceProvider
from ignite.app.providers.mail import MailServiceProvider
from ignite.app.providers.notifications import NotificationServiceProvider
from ignite.app.providers.policies import PolicyServiceProvider
from ignite.app.providers.queue import QueueServiceProvider

__all__ = [
    "AiServiceProvider",
    "AppServiceProvider",
    "AuthServiceProvider",
    "BroadcastingServiceProvider",
    "CacheServiceProvider",
    "DatabaseServiceProvider",
    "EventServiceProvider",
    "FilesystemServiceProvider",
    "LoggingServiceProvider",
    "MailServiceProvider",
    "NotificationServiceProvider",
    "PolicyServiceProvider",
    "QueueServiceProvider",
]
