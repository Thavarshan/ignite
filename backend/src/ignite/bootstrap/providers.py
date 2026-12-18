"""Registered service providers.

The provider list loaded by the container factory.
"""

from dishka import Provider

from ignite.app.providers import (
    AiServiceProvider,
    AppServiceProvider,
    AuthServiceProvider,
    BroadcastingServiceProvider,
    CacheServiceProvider,
    DatabaseServiceProvider,
    EventServiceProvider,
    FilesystemServiceProvider,
    LoggingServiceProvider,
    MailServiceProvider,
    NotificationServiceProvider,
    PolicyServiceProvider,
    QueueServiceProvider,
)

PROVIDERS: list[type[Provider]] = [
    LoggingServiceProvider,
    AppServiceProvider,
    CacheServiceProvider,
    DatabaseServiceProvider,
    FilesystemServiceProvider,
    QueueServiceProvider,
    MailServiceProvider,
    NotificationServiceProvider,
    BroadcastingServiceProvider,
    AuthServiceProvider,
    AiServiceProvider,
    EventServiceProvider,
    PolicyServiceProvider,
]
