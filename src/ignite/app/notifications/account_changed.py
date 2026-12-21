"""Account changed notification.

This module implements the account changed notification.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.notifications.notification import Notification


@dataclass(frozen=True, kw_only=True)
class AccountChangedNotification(Notification):
    """Notification describing a user account change.

    Delivered through the notifier to the affected account.
    """

    @classmethod
    def for_user(
        cls,
        *,
        email: str,
        message: str,
    ) -> AccountChangedNotification:
        """Build an account-change notification.

        Args:
            email: Email address.
            message: Message text.

        Returns:
            An account-change notification.
        """
        return cls(recipient=email, message=message)
