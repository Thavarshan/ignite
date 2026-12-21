"""Test double for FakeAuth.

This module implements the FakeAuth test double.
"""

from ignite.app.models.user import User


class FakeAuth:
    """Authentication stub that resolves a fixed user."""

    def __init__(self, user: User) -> None:
        """Store the user to resolve."""
        self.user = user
        self.requested: list[str] = []

    async def user_from_token(self, token: str) -> User:
        """Record the token and return the fixed user."""
        self.requested.append(token)
        return self.user
