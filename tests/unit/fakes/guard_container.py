"""Test double for GuardContainer.

This module implements the GuardContainer test double.
"""

from ignite.app.contracts.authenticator import Authenticator
from tests.unit.fakes.fake_auth import FakeAuth


class GuardContainer:
    """Container stub that returns a single service."""

    def __init__(self, auth: FakeAuth) -> None:
        """Store the service to return."""
        self.auth = auth

    async def get(self, dependency: type[Authenticator]) -> FakeAuth:
        """Return the stored service."""
        return self.auth
