"""Password reset mail.

This module builds the message that contains a single-use reset link.
"""

from __future__ import annotations

from dataclasses import dataclass

from ignite.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class PasswordResetMail(MailMessage):
    """A single-use link to reset an account password.

    The link lifetime is included in the message body.
    """

    @classmethod
    def for_user(
        cls,
        *,
        name: str,
        email: str,
        link: str,
        expires_in_minutes: int,
    ) -> PasswordResetMail:
        """Build a reset message for ``name`` and ``email``.

        Args:
            name: Recipient's name.
            email: Recipient's email address.
            link: URL containing the single-use token.
            expires_in_minutes: Link lifetime shown to the recipient.

        Returns:
            A ready-to-send password reset message.
        """
        return cls(
            to=email,
            subject="Reset your Ignite password",
            body=(
                f"Hi {name},\n\nUse this one-time link to reset your "
                f"Ignite password. It expires in {expires_in_minutes} "
                f"minutes:\n\n{link}\n\nIf you did not request this, "
                "you can ignore this email."
            ),
        )
