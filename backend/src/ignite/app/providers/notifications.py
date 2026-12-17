"""Notification service provider.

This module implements the notification service provider.
"""

from dishka import Provider, Scope

from ignite.app.contracts.notifier import Notifier
from ignite.app.notifications import LogNotifier


class NotificationServiceProvider(Provider):
    """Bind the notification transport.

    The notification transport is bound.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(self.notifier, scope=Scope.APP)

    def notifier(self) -> Notifier:
        """Provide the notification transport.

        Returns:
            The notification transport.
        """
        return LogNotifier()
