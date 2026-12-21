"""Role changed mail.

This module implements the role changed mail.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class RoleChangedMail(MailMessage):
    """Message telling a user that an elevated role was granted or removed.

    Queued by the role change notification listener for the mail queue.
    """

    @classmethod
    def for_user(
        cls,
        *,
        email: str,
        role_name: str,
        assigned: bool,
    ) -> RoleChangedMail:
        """Build a role change message for a user.

        Args:
            email: Email address of the user.
            role_name: Name of the role that changed.
            assigned: Whether the role was granted rather than removed.

        Returns:
            A role change message for the user.
        """
        action = "granted to" if assigned else "removed from"
        return cls(
            to=email,
            subject=f"The {role_name} role was {action} your account",
            body=f"The {role_name} role was {action} your Ignite account.",
        )
